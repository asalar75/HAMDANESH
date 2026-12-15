"""Blocklist storage (keyed hashes only). No endpoint, no enforcement wiring in M2.5."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import re
import uuid

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.audit.models import BlocklistEntry
from apps.audit.models.audit import BLOCK_KINDS

from .redaction import AuditValidationError

_DOMAIN = b"hamdanesh.audit.blocklist.v1:"


def hash_value(kind: str, raw: str) -> str:
    """HMAC-SHA256(key=OTP_HMAC_KEY, domain||kind||value) → 64 hex chars. Raw is never stored."""
    if kind not in BLOCK_KINDS:
        raise AuditValidationError("invalid kind")
    if not isinstance(raw, str) or not raw.strip() or len(raw) > 128:
        raise AuditValidationError("invalid value")
    value = raw.strip()
    if kind == "ip":
        try:
            value = str(ipaddress.ip_address(value))
        except ValueError as exc:
            raise AuditValidationError("invalid ip") from exc
    key = settings.OTP_HMAC_KEY.encode()
    if not key:
        raise AuditValidationError("hash key not configured")
    msg = _DOMAIN + kind.encode() + b":" + value.encode()
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


def add_entry(*, kind, raw_value, reason, created_by=None, expires_at=None) -> BlocklistEntry:
    if not isinstance(reason, str) or not re.fullmatch(r"[a-z][a-z0-9_ ]{0,119}", reason):
        raise AuditValidationError("invalid reason")
    digest = hash_value(kind, raw_value)
    try:
        with transaction.atomic():
            return BlocklistEntry.objects.create(
                id=uuid.uuid4(),
                kind=kind,
                value_hash=digest,
                reason=reason,
                created_by=created_by,
                created_at=timezone.now(),
                expires_at=expires_at,
            )
    except IntegrityError:
        return BlocklistEntry.objects.get(kind=kind, value_hash=digest)


def is_blocked(kind: str, raw_value: str) -> bool:
    digest = hash_value(kind, raw_value)
    now = timezone.now()
    return (
        BlocklistEntry.objects.filter(kind=kind, value_hash=digest)
        .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
        .exists()
    )
