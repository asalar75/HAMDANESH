"""Security-event lifecycle. Resolution is a service-level permission check (not view-only)."""

from __future__ import annotations

import uuid

from django.db import transaction
from django.utils import timezone

from apps.audit.models import SecurityEvent
from apps.common.contracts import audit as audit_port
from apps.rbac.services import access as rbac_access

from .recorder import record_event

RESOLVE_PERMISSION = "audit.security_event.resolve"


def _maybe_uuid(value) -> uuid.UUID | None:
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except (ValueError, TypeError):
        return None


class SecurityEventNotFound(Exception):
    pass


class AlreadyResolved(Exception):
    pass


def resolve_security_event(*, event_id, actor_id) -> SecurityEvent:
    """Close an open security event once. Denied/unknown actors get ``AccessDenied``.

    The permission is granted to no role in M2.5, so nobody can resolve until the owner decides.
    """
    if not rbac_access.has_permission(actor_id, RESOLVE_PERMISSION):
        audit_port.emit_audit_event(  # best-effort: never masks the real denial
            audit_port.AuditEventData(
                action="audit.security_event.resolve",
                outcome="denied",
                actor_user_id=actor_id if isinstance(actor_id, uuid.UUID) else None,
                target_type="security_event",
                target_id=_maybe_uuid(event_id),
            )
        )
        raise rbac_access.AccessDenied()
    try:
        eid = event_id if isinstance(event_id, uuid.UUID) else uuid.UUID(str(event_id))
    except (ValueError, TypeError) as exc:
        raise SecurityEventNotFound() from exc
    with transaction.atomic():
        event = SecurityEvent.objects.select_for_update().filter(id=eid).first()
        if event is None:
            raise SecurityEventNotFound()
        if event.resolved_at is not None:
            raise AlreadyResolved()
        event.resolved_at = timezone.now()
        event.resolved_by = uuid.UUID(str(actor_id))
        event.save(update_fields=["resolved_at", "resolved_by"])
        record_event(
            action="audit.security_event.resolve",
            outcome="success",
            actor_user_id=actor_id,
            actor_roles=rbac_access.active_role_codes(actor_id),
            target_type="security_event",
            target_id=eid,
        )
    return event
