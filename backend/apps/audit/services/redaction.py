"""Allowlist validation of audit ``metadata``/``details`` (never stores secrets/PII).

A violation raises :class:`AuditValidationError` whose message names the KEY and the RULE only,
never the offending value (the value could be the secret itself).
"""

from __future__ import annotations

import json
import re
import uuid
from typing import Any

MAX_KEYS = 16
MAX_STR = 200
MAX_JSON_BYTES = 2048
MAX_INT = 100_000
_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
# Key names that signal secrets/PII; checked as substrings of the lower-cased key.
_FORBIDDEN_KEY_PARTS = (
    "otp",
    "token",
    "secret",
    "password",
    "passwd",
    "phone",
    "mobile",
    "msisdn",
    "card",
    "pan",
    "authorization",
    "cookie",
    "hash",
    "credential",
    "national_id",
    "document",
    "signature",
    "bearer",
    "cvv",
    "email",
    "address",
    "sheba",
    "iban",
    "birth",
    "name",
)
_FORBIDDEN_EXACT_KEYS = frozenset({"ip", "nid"})
_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?98|0)?9\d{9}(?!\d)")
_JWT_RE = re.compile(r"[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
_TOKENISH_RE = re.compile(r"[A-Za-z0-9_\-+/=]{32,}")  # long opaque strings: tokens/hashes/keys
_DIGITS_RE = re.compile(r"\d{6}|\d{13,19}")  # OTP-like / card-like digit runs (whole value)


_DIGITS_TABLE = {ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")} | {
    ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")
}


class AuditValidationError(ValueError):
    pass


def _check_string(key: str, value: str) -> str:
    value_n = value.translate(_DIGITS_TABLE)
    if _UUID_RE.fullmatch(value):  # identifiers are fine (a UUID is not a secret)
        return value
    if len(value) > MAX_STR:
        raise AuditValidationError(f"metadata[{key}] too long")
    squeezed = re.sub(r"[\s\-().]", "", value_n)
    if _PHONE_RE.search(value_n) or _PHONE_RE.search(squeezed):
        raise AuditValidationError(f"metadata[{key}] looks like a phone number")
    if _JWT_RE.search(value):
        raise AuditValidationError(f"metadata[{key}] looks like a token")
    if _TOKENISH_RE.search(value):
        raise AuditValidationError(f"metadata[{key}] looks like an opaque secret")
    if _DIGITS_RE.fullmatch(squeezed):
        raise AuditValidationError(f"metadata[{key}] looks like an OTP/card number")
    return value


def sanitize(data: Any, *, label: str = "metadata") -> dict[str, Any]:
    """Return a flat, bounded, JSON-safe copy or raise ``AuditValidationError``."""
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise AuditValidationError(f"{label} must be an object")
    if len(data) > MAX_KEYS:
        raise AuditValidationError(f"{label} has too many keys")
    clean: dict[str, Any] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not _KEY_RE.match(key):
            raise AuditValidationError(f"{label} has an invalid key name")
        if key in _FORBIDDEN_EXACT_KEYS or any(part in key for part in _FORBIDDEN_KEY_PARTS):
            raise AuditValidationError(f"{label}[{key}] is a forbidden key")
        if value is None or isinstance(value, bool):
            clean[key] = value
        elif isinstance(value, int):
            if abs(value) >= MAX_INT:  # counters only: blocks int-encoded OTPs/phones/card numbers
                raise AuditValidationError(f"{label}[{key}] integer too large")
            clean[key] = value
        elif isinstance(value, uuid.UUID):
            clean[key] = str(value)
        elif isinstance(value, str):
            clean[key] = _check_string(key, value)
        else:  # floats, bytes, lists, dicts, objects: not allowed (flat scalars only)
            raise AuditValidationError(f"{label}[{key}] has an unsupported type")
    if len(json.dumps(clean, ensure_ascii=False).encode()) > MAX_JSON_BYTES:
        raise AuditValidationError(f"{label} is too large")
    return clean
