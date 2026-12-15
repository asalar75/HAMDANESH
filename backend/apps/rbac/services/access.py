"""Public RBAC interface used by other modules (the ONLY entry point; models/api are private).

Every decision is fail-closed: anonymous user, unknown permission, revoked grant, unknown role or
a scope/organization mismatch all deny. Authorisation for sensitive operations is enforced HERE
(the service layer), not only in DRF views (docs/SECURITY.md §4).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.apps import apps
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.common.contracts import audit as audit_port
from apps.rbac.models import Role, RoleChangeRequest, UserRole

from . import catalog

logger = logging.getLogger(__name__)

GRANT = "rbac.role.grant"
REVOKE = "rbac.role.revoke"
READ = "rbac.role.read"


class AccessDenied(DjangoPermissionDenied):
    """Maps to 403 ``permission_denied`` in the API error handler."""


class RbacError(Exception):
    code = "rbac_error"


class UnknownRole(RbacError):
    code = "unknown_role"


class UnknownUser(RbacError):
    code = "unknown_user"


class InvalidScope(RbacError):
    code = "invalid_scope"


class ApprovalRequired(RbacError):
    """Privileged roles change only through request_privileged_change + a distinct approver."""

    code = "approval_required"


class NotPrivilegedRole(RbacError):
    code = "not_privileged_role"


class NoChange(RbacError):
    code = "no_change"


class InvalidChangeRequest(RbacError):
    """Unknown, already executed or expired request (one indistinguishable error)."""

    code = "invalid_change_request"


@dataclass(frozen=True)
class GrantResult:
    grant_id: uuid.UUID
    created: bool


def _log_safe(value) -> str:
    """One line, bounded: caller-supplied values must not forge log lines."""
    return "".join(c if c.isprintable() else "?" for c in str(value))[:80]


def _event(kind: str, **fields) -> None:
    # Structured log line (kept in addition to the durable audit rows written by ``_audit``).
    logger.warning(
        "security_event kind=%s %s",
        kind,
        " ".join(f"{k}={_log_safe(v)}" for k, v in fields.items()),
    )


def _safe_role(code) -> str:
    """Caller-supplied role codes are untrusted: only real catalog roles are echoed into audit
    metadata; anything else becomes ``invalid`` (it must never make an audit write fail)."""
    known = {r.code for r in catalog.ROLES} | set(catalog.FUTURE_ROLE_CODES)
    return code if isinstance(code, str) and code in known else "invalid"


def _audit(
    action: str,
    outcome: str,
    *,
    actor=None,
    target=None,
    strict: bool = False,
    **metadata,
) -> None:
    """Write a durable audit row through the audit port.

    ``strict=True`` is used for SUCCESS events of sensitive operations: the event is written in
    the operation's own transaction and a failure aborts the operation (no unaudited privilege
    change). Denied/error events are best-effort and can never mask the real authorization error.
    """
    audit_port.emit_audit_event(
        audit_port.AuditEventData(
            action=action,
            outcome=outcome,
            actor_user_id=_as_uuid(actor),
            target_type="user",
            target_id=_as_uuid(target),
            metadata={k: v for k, v in metadata.items() if v is not None},
        ),
        strict=strict,
    )


def _privilege_security(severity: str, user_id, **details) -> None:
    audit_port.emit_security_event(
        audit_port.SecurityEventData(
            kind="privilege_change",
            severity=severity,
            user_id=_as_uuid(user_id),
            details={k: v for k, v in details.items() if v is not None},
        )
    )


def _as_uuid(value) -> uuid.UUID | None:
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError):
        return None


def has_permission(user_id, permission_code: str, *, organization_id=None) -> bool:
    """True only if the user holds an ACTIVE grant of a role carrying ``permission_code``.

    ``organization_id=None`` matches platform-wide grants only; an organisation id matches only
    grants made for exactly that organisation (scope mismatch ⇒ deny).
    """
    uid = _as_uuid(user_id)
    if uid is None or not isinstance(permission_code, str):
        return False
    if not catalog.PERMISSION_CODE_RE.match(permission_code):
        return False
    return UserRole.objects.filter(
        user_id=uid,
        revoked_at__isnull=True,
        organization_id=organization_id,
        role__role_permissions__permission__code=permission_code,
    ).exists()


def require_permission(user_id, permission_code: str, *, organization_id=None) -> None:
    if not has_permission(user_id, permission_code, organization_id=organization_id):
        raise AccessDenied()


def active_role_codes(user_id) -> list[str]:
    """Distinct codes of the user's ACTIVE roles (sorted). Revoked grants never appear."""
    uid = _as_uuid(user_id)
    if uid is None:
        return []
    codes = UserRole.objects.filter(user_id=uid, revoked_at__isnull=True).values_list(
        "role__code", flat=True
    )
    return sorted(set(codes))


def roles_of(*, actor_id, target_user_id) -> list[str]:
    """A user may always read their OWN roles; anyone else's requires ``rbac.role.read``."""
    actor, target = _as_uuid(actor_id), _as_uuid(target_user_id)
    if actor is None or target is None:
        raise AccessDenied()
    if actor != target:
        require_permission(actor, READ)
    return active_role_codes(target)


def _role(code: str) -> Role:
    role = Role.objects.filter(code=code).first()
    if role is None:  # unseeded or future role (org_admin/moderator/support_agent)
        raise UnknownRole(code)
    return role


def _check_scope(role: Role, organization_id) -> None:
    if role.scope == Role.Scope.PLATFORM and organization_id is not None:
        raise InvalidScope("platform role cannot carry an organization")
    if role.scope == Role.Scope.ORGANIZATION and organization_id is None:
        raise InvalidScope("organization role needs an organization")


def _create_grant(*, target: uuid.UUID, role: Role, organization_id, granted_by) -> GrantResult:
    if not apps.get_model("identity", "User").objects.filter(id=target).exists():
        raise UnknownUser(str(target))
    try:
        with transaction.atomic():
            grant = UserRole.objects.create(
                user_id=target,
                role=role,
                organization_id=organization_id,
                granted_by_id=granted_by,
                granted_at=timezone.now(),
            )
        return GrantResult(grant.id, True)
    except IntegrityError:  # the partial unique index: an active grant already exists
        existing = UserRole.objects.get(
            user_id=target, role=role, organization_id=organization_id, revoked_at__isnull=True
        )
        return GrantResult(existing.id, False)


def assign_role(*, actor_id, target_user_id, role_code: str, organization_id=None) -> GrantResult:
    """Grant a role on behalf of a human actor who holds ``rbac.role.grant`` (idempotent)."""
    actor, target = _as_uuid(actor_id), _as_uuid(target_user_id)
    if actor is None or target is None or not has_permission(actor, GRANT):
        _event("role_grant_denied", actor=actor_id, target=target_user_id, role=role_code)
        _audit(
            "rbac.role.grant",
            "denied",
            actor=actor,
            target=target,
            role=_safe_role(role_code),
            why="no_permission",
        )
        raise AccessDenied()
    role = _role(role_code)
    _check_scope(role, organization_id)
    if role.code in catalog.PRIVILEGED_ROLE_CODES:
        # P-24: never a single-actor grant (this also makes self-elevation impossible).
        _event("privileged_direct_grant_denied", actor=actor, target=target, role=role.code)
        _audit(
            "rbac.role.grant",
            "denied",
            actor=actor,
            target=target,
            role=_safe_role(role.code),
            why="approval_required",
        )
        _privilege_security("warning", actor, role=_safe_role(role.code), why="direct_grant_denied")
        raise ApprovalRequired(role.code)
    with transaction.atomic():
        result = _create_grant(
            target=target, role=role, organization_id=organization_id, granted_by=actor
        )
        if result.created:  # an idempotent no-op writes no event (no duplicates on retry)
            _audit(
                "rbac.role.grant",
                "success",
                actor=actor,
                target=target,
                strict=True,
                role=_safe_role(role.code),
                grant_id=result.grant_id,
            )
    if result.created:
        _event(
            "role_granted",
            actor=actor,
            target=target,
            role=_safe_role(role.code),
            grant=result.grant_id,
        )
    return result


def assign_role_as_system(*, target_user_id, role_code: str, reason: str) -> GrantResult:
    """Explicit, logged system grant (``granted_by`` NULL). Never for a privileged role.

    Not reachable from any endpoint. ``ensure_default_client_role`` (P-23, run on every OTP login)
    is the only M2.4 caller; other server-side flows need their own owner approval.
    """
    target = _as_uuid(target_user_id)
    if target is None or not reason or not reason.strip():
        raise AccessDenied()
    if role_code not in catalog.SYSTEM_ASSIGNABLE_ROLE_CODES:
        _event("system_grant_denied", target=target, role=role_code)
        _audit(
            "rbac.role.grant",
            "denied",
            target=target,
            role=_safe_role(role_code),
            why="system_not_allowed",
        )
        raise AccessDenied()
    role = _role(role_code)
    _check_scope(role, None)
    with transaction.atomic():
        result = _create_grant(target=target, role=role, organization_id=None, granted_by=None)
        if result.created:
            _audit(
                "rbac.role.grant",
                "success",
                target=target,
                strict=True,
                role=_safe_role(role.code),
                grant_id=result.grant_id,
                via="system",
            )
    if result.created:
        _event(
            "role_granted_system",
            target=target,
            role=_safe_role(role.code),
            reason=reason.strip()[:64],
        )
    return result


def revoke_role(*, actor_id, target_user_id, role_code: str, organization_id=None) -> bool:
    """Revoke an active grant (``revoked_at``; the row is kept). False if there was none."""
    actor, target = _as_uuid(actor_id), _as_uuid(target_user_id)
    if actor is None or target is None or not has_permission(actor, REVOKE):
        _event("role_revoke_denied", actor=actor_id, target=target_user_id, role=role_code)
        _audit(
            "rbac.role.revoke",
            "denied",
            actor=actor,
            target=target,
            role=_safe_role(role_code),
            why="no_permission",
        )
        raise AccessDenied()
    if role_code in catalog.PRIVILEGED_ROLE_CODES:
        _event("privileged_direct_revoke_denied", actor=actor, target=target, role=role_code)
        _audit(
            "rbac.role.revoke",
            "denied",
            actor=actor,
            target=target,
            role=_safe_role(role_code),
            why="approval_required",
        )
        _privilege_security(
            "warning", actor, role=_safe_role(role_code), why="direct_revoke_denied"
        )
        raise ApprovalRequired(role_code)
    with transaction.atomic():
        updated = UserRole.objects.filter(
            user_id=target,
            role__code=role_code,
            organization_id=organization_id,
            revoked_at__isnull=True,
        ).update(revoked_at=timezone.now())
        if updated:
            _audit(
                "rbac.role.revoke",
                "success",
                actor=actor,
                target=target,
                strict=True,
                role=_safe_role(role_code),
            )
    if updated:
        _event("role_revoked", actor=actor, target=target, role=role_code)
    return updated == 1


# ------------------------------------------------------------------ default client role (P-23)
def ensure_default_client_role(user_id) -> bool:
    """Give a user the ``client`` role at login unless they ever had it (P-23, option A).

    Atomic and idempotent: concurrent calls create at most one grant (partial unique index);
    a login repairs an incomplete initial assignment; if a ``client`` grant EXISTS in any state
    (active or previously revoked) nothing is granted again, so a revocation is never undone.
    Returns True only when a grant was created. Never raises for a missing/unseeded role: login
    must keep working, the problem is logged loudly and permissions stay fail-closed.
    """
    uid = _as_uuid(user_id)
    if uid is None:
        return False
    role = Role.objects.filter(code="client").first()
    if role is None:
        logger.error("rbac_default_role_missing role=client (run `manage.py seed_rbac`)")
        _audit(
            "rbac.role.grant",
            "error",
            target=uid,
            role="client",
            via="default_on_login",
            why="role_missing",
        )
        return False
    if UserRole.objects.filter(user_id=uid, role=role, organization_id__isnull=True).exists():
        return False  # active, or revoked earlier: do not (re)grant
    with transaction.atomic():
        result = _create_grant(target=uid, role=role, organization_id=None, granted_by=None)
        if result.created:
            _audit(
                "rbac.role.grant",
                "success",
                target=uid,
                strict=True,
                role="client",
                grant_id=result.grant_id,
                via="default_on_login",
            )
    if result.created:
        _event("role_granted_system", target=uid, role="client", reason="default_on_login")
    return result.created


# ------------------------------------------------------------------ privileged roles (P-24)
@dataclass(frozen=True)
class ChangeRequestResult:
    request_id: uuid.UUID
    created: bool


def _holds_active(target: uuid.UUID, role: Role) -> bool:
    return UserRole.objects.filter(
        user_id=target, role=role, organization_id__isnull=True, revoked_at__isnull=True
    ).exists()


def request_privileged_change(
    *, actor_id, target_user_id, role_code: str, action: str
) -> ChangeRequestResult:
    """Step 1 of two-person control: an authorised actor asks to grant/revoke a privileged role.

    Nothing changes until a DIFFERENT authorised user approves (step 2). The actor may not
    target themselves. Idempotent while a request for the same change is pending.
    """
    actor, target = _as_uuid(actor_id), _as_uuid(target_user_id)
    if action not in RoleChangeRequest.Action.ALL:
        raise InvalidChangeRequest(action)
    needed = GRANT if action == RoleChangeRequest.Action.GRANT else REVOKE
    if actor is None or target is None or not has_permission(actor, needed):
        _event("privileged_change_request_denied", actor=actor_id, target=target_user_id)
        _audit(
            "rbac.role_change.request",
            "denied",
            actor=actor,
            target=target,
            role=_safe_role(role_code),
            change=_safe_role(action),
            why="no_permission",
        )
        _privilege_security(
            "warning",
            actor,
            role=_safe_role(role_code),
            change=_safe_role(action),
            why="request_denied",
        )
        raise AccessDenied()
    if actor == target:
        _event("privileged_self_elevation_denied", actor=actor, role=role_code, action=action)
        _audit(
            "rbac.role_change.request",
            "denied",
            actor=actor,
            target=target,
            role=_safe_role(role_code),
            change=_safe_role(action),
            why="self_target",
        )
        _privilege_security(
            "critical",
            actor,
            role=_safe_role(role_code),
            change=_safe_role(action),
            why="self_elevation",
        )
        raise AccessDenied()
    role = _role(role_code)
    if role.code not in catalog.PRIVILEGED_ROLE_CODES:
        raise NotPrivilegedRole(role.code)
    if not apps.get_model("identity", "User").objects.filter(id=target).exists():
        raise UnknownUser(str(target))
    held = _holds_active(target, role)
    if (action == RoleChangeRequest.Action.GRANT) == held:
        raise NoChange(f"{action} {role.code}")  # grant of a held role / revoke of a missing one
    now = timezone.now()
    try:
        with transaction.atomic():
            # A pending request whose TTL passed is closed (kept as history) so that it can
            # neither be approved nor block a fresh request for the same change.
            RoleChangeRequest.objects.filter(
                target_user_id=target,
                role=role,
                action=action,
                status=RoleChangeRequest.Status.PENDING,
                expires_at__lte=now,
            ).update(status=RoleChangeRequest.Status.EXPIRED, decided_at=now)
            req = RoleChangeRequest.objects.create(
                action=action,
                target_user_id=target,
                role=role,
                requested_by_id=actor,
                requested_at=now,
                expires_at=now + timedelta(seconds=catalog.PRIVILEGED_CHANGE_TTL_SECONDS),
            )
            _audit(
                "rbac.role_change.request",
                "success",
                actor=actor,
                target=target,
                strict=True,
                role=_safe_role(role.code),
                change=action,
                request_id=req.id,
            )
    except IntegrityError as exc:
        # Only the "one live pending request" uniqueness means idempotency; anything else is a bug.
        constraint = getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None)
        if constraint != "uq_rbac_change_pending":
            raise
        existing = RoleChangeRequest.objects.get(
            target_user_id=target,
            role=role,
            action=action,
            status=RoleChangeRequest.Status.PENDING,
        )
        return ChangeRequestResult(existing.id, False)
    _event(
        "privileged_change_requested",
        actor=actor,
        target=target,
        role=_safe_role(role.code),
        action=action,
    )
    return ChangeRequestResult(req.id, True)


def approve_privileged_change(*, approver_id, request_id) -> uuid.UUID:
    """Public entry point: runs the approval and records DENIED/ERROR outside its transaction.

    A denial raised inside the atomic block would roll back its own audit row, so denials are
    recorded here, after the rollback. Success is recorded inside (strict, same transaction).
    """
    try:
        return _approve_privileged_change(approver_id=approver_id, request_id=request_id)
    except AccessDenied as exc:
        why = getattr(exc, "audit_why", "no_permission")
        _audit(
            "rbac.role_change.approve",
            "denied",
            actor=approver_id,
            request_id=_as_uuid(request_id),
            why=why,
        )
        _privilege_security("warning", approver_id, why=f"approval_{why}")
        raise
    except (InvalidChangeRequest, NoChange) as exc:
        _audit(
            "rbac.role_change.approve",
            "error",
            actor=approver_id,
            request_id=_as_uuid(request_id),
            why="nochange" if isinstance(exc, NoChange) else "invalidchangerequest",
        )
        raise


def _denied(why: str) -> AccessDenied:
    exc = AccessDenied()
    exc.audit_why = why
    return exc


def _approve_privileged_change(*, approver_id, request_id) -> uuid.UUID:
    """Step 2: a distinct authorised approver executes the pending change atomically.

    The approver is the AUTHENTICATED caller (``approver_id``), never a field of the request.
    Requester, approver and target must be pairwise distinct; both requester and approver must
    still hold the permission now. Returns the id of the affected user-role row.
    """
    approver, rid = _as_uuid(approver_id), _as_uuid(request_id)
    if approver is None or rid is None:
        raise AccessDenied()
    now = timezone.now()
    with transaction.atomic():
        req = (
            RoleChangeRequest.objects.select_for_update()
            .select_related("role")
            .filter(id=rid)
            .first()
        )
        if req is None or req.status != RoleChangeRequest.Status.PENDING or req.expires_at <= now:
            raise InvalidChangeRequest()
        needed = GRANT if req.action == RoleChangeRequest.Action.GRANT else REVOKE
        if approver in (req.requested_by_id, req.target_user_id):
            _event("privileged_approval_denied", approver=approver, request=rid, why="not_distinct")
            raise _denied("not_distinct")
        if not has_permission(approver, needed) or not has_permission(req.requested_by_id, needed):
            _event(
                "privileged_approval_denied", approver=approver, request=rid, why="no_permission"
            )
            raise _denied("no_permission")
        if req.action == RoleChangeRequest.Action.GRANT:
            row_id = _create_grant(
                target=req.target_user_id,
                role=req.role,
                organization_id=None,
                granted_by=req.requested_by_id,
            ).grant_id
        else:
            row = UserRole.objects.filter(
                user_id=req.target_user_id,
                role=req.role,
                organization_id__isnull=True,
                revoked_at__isnull=True,
            ).first()
            if row is None:
                raise NoChange("revoke of a role that is not active")
            UserRole.objects.filter(id=row.id).update(revoked_at=now)
            row_id = row.id
        req.status = RoleChangeRequest.Status.EXECUTED
        req.approved_by_id = approver
        req.decided_at = now
        req.save(update_fields=["status", "approved_by", "decided_at"])
        _audit(
            "rbac.role_change.approve",
            "success",
            actor=approver,
            target=req.target_user_id,
            strict=True,
            role=_safe_role(req.role.code),
            change=req.action,
            request_id=rid,
            requested_by=req.requested_by_id,
        )
    _event(
        "privileged_change_executed",
        requested_by=req.requested_by_id,
        approved_by=approver,
        target=req.target_user_id,
        role=_safe_role(req.role.code),
        action=req.action,
    )
    _privilege_security(
        "info",
        req.target_user_id,
        role=_safe_role(req.role.code),
        change=req.action,
        request_id=rid,
    )
    return row_id
