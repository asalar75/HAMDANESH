"""Public RBAC interface used by other modules (the ONLY entry point; models/api are private).

Every decision is fail-closed: anonymous user, unknown permission, revoked grant, unknown role or
a scope/organization mismatch all deny. Authorisation for sensitive operations is enforced HERE
(the service layer), not only in DRF views (docs/SECURITY.md §4).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass

from django.apps import apps
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.rbac.models import Role, UserRole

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


@dataclass(frozen=True)
class GrantResult:
    grant_id: uuid.UUID
    created: bool


def _event(kind: str, **fields) -> None:
    # Security events are log lines until the audit module (M2.5) exists.
    logger.warning(
        "security_event kind=%s %s", kind, " ".join(f"{k}={v}" for k, v in fields.items())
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
        raise AccessDenied()
    role = _role(role_code)
    _check_scope(role, organization_id)
    if role.code in catalog.PRIVILEGED_ROLE_CODES and actor == target:
        _event("privileged_self_grant_denied", actor=actor, role=role.code)
        raise AccessDenied()  # no one may grant themselves a privileged role
    result = _create_grant(
        target=target, role=role, organization_id=organization_id, granted_by=actor
    )
    if result.created:
        _event("role_granted", actor=actor, target=target, role=role.code, grant=result.grant_id)
    return result


def assign_role_as_system(*, target_user_id, role_code: str, reason: str) -> GrantResult:
    """Explicit, logged system grant (``granted_by`` NULL). Never for a privileged role.

    Not reachable from any endpoint: it exists for server-side flows that the owner approves
    (e.g. default ``client`` on sign-up is an OPEN QUESTION and is NOT wired in M2.4).
    """
    target = _as_uuid(target_user_id)
    if target is None or not reason or not reason.strip():
        raise AccessDenied()
    if role_code not in catalog.SYSTEM_ASSIGNABLE_ROLE_CODES:
        _event("system_grant_denied", target=target, role=role_code)
        raise AccessDenied()
    role = _role(role_code)
    _check_scope(role, None)
    result = _create_grant(target=target, role=role, organization_id=None, granted_by=None)
    if result.created:
        _event("role_granted_system", target=target, role=role.code, reason=reason.strip()[:64])
    return result


def revoke_role(*, actor_id, target_user_id, role_code: str, organization_id=None) -> bool:
    """Revoke an active grant (``revoked_at``; the row is kept). False if there was none."""
    actor, target = _as_uuid(actor_id), _as_uuid(target_user_id)
    if actor is None or target is None or not has_permission(actor, REVOKE):
        _event("role_revoke_denied", actor=actor_id, target=target_user_id, role=role_code)
        raise AccessDenied()
    updated = UserRole.objects.filter(
        user_id=target,
        role__code=role_code,
        organization_id=organization_id,
        revoked_at__isnull=True,
    ).update(revoked_at=timezone.now())
    if updated:
        _event("role_revoked", actor=actor, target=target, role=role_code)
    return updated == 1
