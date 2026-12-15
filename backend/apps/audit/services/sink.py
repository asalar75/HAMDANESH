"""Implements the shared-kernel audit port on top of the recorder (+ roles snapshot via rbac)."""

from __future__ import annotations

from apps.common.contracts.audit import AuditEventData, SecurityEventData
from apps.rbac.services import access as rbac_access

from . import recorder


class DbAuditSink:
    def audit_event(self, data: AuditEventData) -> None:
        roles = None
        if data.actor_user_id is not None:
            roles = rbac_access.active_role_codes(data.actor_user_id)  # snapshot at the moment
        recorder.record_event(
            action=data.action,
            outcome=data.outcome,
            actor_user_id=data.actor_user_id,
            actor_roles=roles,
            target_type=data.target_type,
            target_id=data.target_id,
            metadata=data.metadata,
        )

    def security_event(self, data: SecurityEventData) -> None:
        recorder.record_security_event(
            kind=data.kind, severity=data.severity, user_id=data.user_id, details=data.details
        )
