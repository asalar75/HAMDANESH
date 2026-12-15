"""Typed, validated writers for ``audit_events`` / ``audit_security_events``.

Writes use the CALLER's connection, so a recorded event commits or rolls back together with the
surrounding transaction. Context (request id, IP, user agent) comes from the request context.
"""

from __future__ import annotations

import ipaddress
import re
import uuid

from django.db import transaction
from django.utils import timezone

from apps.audit.models import AuditEvent, SecurityEvent
from apps.audit.models.audit import OUTCOMES, SEVERITIES
from apps.common.contracts.audit import SECURITY_KINDS
from apps.common.request_context import get_client_ip, get_request_id, get_user_agent

from .redaction import AuditValidationError, sanitize

ACTION_RE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*){1,3}$")
TARGET_TYPE_RE = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
_MAX_ROLES = 16


def _uuid(value, what: str) -> uuid.UUID | None:
    if value is None:
        return None
    if isinstance(value, uuid.UUID):
        return value
    try:
        return uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise AuditValidationError(f"{what} is not a UUID") from exc


def _ip() -> str | None:
    raw = get_client_ip()
    if not raw:
        return None
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


def _clean_ua(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = "".join(ch for ch in raw if ch.isprintable())[:255]  # drops NUL/control chars
    return cleaned or None


def _request_uuid() -> uuid.UUID | None:
    try:
        return uuid.UUID(get_request_id())  # non-UUID request ids (header-supplied) are not stored
    except (ValueError, TypeError):
        return None


def record_event(
    *,
    action: str,
    outcome: str,
    actor_user_id=None,
    actor_roles: list[str] | None = None,
    target_type: str | None = None,
    target_id=None,
    metadata: dict | None = None,
) -> uuid.UUID:
    if not isinstance(action, str) or len(action) > 96 or not ACTION_RE.match(action):
        raise AuditValidationError("invalid action")
    if outcome not in OUTCOMES:
        raise AuditValidationError("invalid outcome")
    if target_type is not None and not TARGET_TYPE_RE.match(str(target_type)):
        raise AuditValidationError("invalid target_type")
    if actor_roles is not None and (
        len(actor_roles) > _MAX_ROLES
        or not all(
            isinstance(r, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,47}", r) for r in actor_roles
        )
    ):
        raise AuditValidationError("invalid actor_roles")
    clean = sanitize(metadata)
    event = AuditEvent(
        id=uuid.uuid4(),
        occurred_at=timezone.now(),
        actor_user_id=_uuid(actor_user_id, "actor_user_id"),
        actor_roles=sorted(set(actor_roles)) if actor_roles is not None else None,
        action=action,
        target_type=target_type,
        target_id=_uuid(target_id, "target_id"),
        ip=_ip(),
        user_agent=_clean_ua(get_user_agent()),
        request_id=_request_uuid(),
        outcome=outcome,
        metadata=clean or None,
    )
    with transaction.atomic():  # savepoint: a failed insert never poisons the caller's transaction
        event.save(force_insert=True)
    return event.id


def record_security_event(
    *, kind: str, severity: str, user_id=None, details: dict | None = None
) -> uuid.UUID:
    if kind not in SECURITY_KINDS:
        raise AuditValidationError("invalid kind")
    if severity not in SEVERITIES:
        raise AuditValidationError("invalid severity")
    event = SecurityEvent(
        id=uuid.uuid4(),
        occurred_at=timezone.now(),
        user_id=_uuid(user_id, "user_id"),
        kind=kind,
        severity=severity,
        ip=_ip(),
        details=sanitize(details, label="details"),
    )
    with transaction.atomic():
        event.save(force_insert=True)
    return event.id
