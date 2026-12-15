"""Audit port (shared kernel): feature modules emit audit/security events through this contract.

``apps.audit`` registers the sink at startup; modules never import ``apps.audit``, so the
dependency graph stays acyclic (audit -> rbac -> common; identity -> rbac/common). Pure Python:
no models/services/api imports (enforced by import-linter).

* ``strict=True``  — a failure to record PROPAGATES (use for the success of a sensitive operation
  inside the operation's own transaction, so operation and audit commit or roll back together).
* ``strict=False`` — a failure is logged loudly (exception class only, never values) and swallowed
  (use for denied/security events so the real authorization error is never masked).
"""

from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass, field
from typing import Any, Protocol

logger = logging.getLogger(__name__)

OUTCOMES = ("success", "denied", "error")
SEVERITIES = ("info", "warning", "critical")
SECURITY_KINDS = (
    "otp_failed",
    "otp_locked",
    "login_new_device",
    "refresh_reuse_detected",
    "rate_limited",
    "privilege_change",
    "suspicious_payment",
    "webhook_signature_invalid",
)


@dataclass(frozen=True)
class AuditEventData:
    action: str  # stable "<module>.<resource>.<action>" (docs/DATABASE.md §22)
    outcome: str  # success | denied | error
    actor_user_id: uuid.UUID | str | None = None
    target_type: str | None = None
    target_id: uuid.UUID | str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class SecurityEventData:
    kind: str
    severity: str
    user_id: uuid.UUID | str | None = None
    details: dict[str, Any] = field(default_factory=dict)


class AuditSink(Protocol):
    def audit_event(self, data: AuditEventData) -> None: ...

    def security_event(self, data: SecurityEventData) -> None: ...


_sink: AuditSink | None = None


def set_sink(sink: AuditSink | None) -> None:
    global _sink
    _sink = sink


def get_sink() -> AuditSink | None:
    return _sink


def emit_audit_event(data: AuditEventData, *, strict: bool = False) -> None:
    _emit("audit_event", data, strict, data.action)


def emit_security_event(data: SecurityEventData, *, strict: bool = False) -> None:
    _emit("security_event", data, strict, data.kind)


def _emit(method: str, data, strict: bool, label: str) -> None:
    sink = _sink
    if sink is None:
        logger.error("audit_sink_missing label=%s (events are only logged)", label)
        if strict:
            raise RuntimeError("audit sink is not registered")
        return
    try:
        getattr(sink, method)(data)
    except Exception as exc:
        # Never log values: only the label and the exception class.
        logger.error("audit_record_failed label=%s error=%s", label, type(exc).__name__)
        if strict:
            raise
