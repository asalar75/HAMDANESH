"""Strict ALLOWLIST for audit ``metadata`` / ``details`` (M2.5-R1).

Only keys registered in :data:`FIELDS` are accepted, and each key carries its own value type:
a closed enum, a UUID, a bounded counter, or a role-code pattern. **Free text is not accepted at
all**, so an e-mail, a name, an address or any other short sensitive string cannot be stored
under an innocent-looking key such as ``note``/``reason``. Adding a key is a code change that
must be reviewed (and documented in docs/SECURITY.md §9).

A violation raises :class:`AuditValidationError` naming only the KEY and the RULE, never the
offending value (the value could be the secret itself).
"""

from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from typing import Any

from apps.rbac.services import catalog

MAX_JSON_BYTES = 2048
MAX_COUNTER = 1000


class AuditValidationError(ValueError):
    pass


def _enum(*allowed: str) -> Callable[[Any], Any]:
    members = frozenset(allowed)

    def check(value: Any) -> Any:
        if not isinstance(value, str) or value not in members:
            raise ValueError
        return value

    return check


def _uuid(value: Any) -> str:
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, str) and len(value) == 36:
        return str(uuid.UUID(value))  # ValueError if malformed
    raise ValueError


# Closed set: the catalog's real roles, the reserved future roles, and the ``invalid`` marker
# that call sites use for an unrecognised caller-supplied code. Anything else is rejected, so a
# one-word lowercase name (``ali``, ``tehran``) cannot be smuggled in as a "role".
ROLE_VALUES = frozenset({r.code for r in catalog.ROLES} | set(catalog.FUTURE_ROLE_CODES))


def _role(value: Any) -> str:
    if isinstance(value, str) and (value in ROLE_VALUES or value == "invalid"):
        return value
    raise ValueError


def _counter(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_COUNTER:
        raise ValueError
    return value


# Mirror of identity.services.profile.EDITABLE_FIELDS (audit must not import identity; a test
# asserts both lists stay identical).
PROFILE_FIELD_NAMES = frozenset(
    {"display_name", "first_name", "last_name", "bio", "locale", "timezone"}
)


def _field_names(value: Any) -> str:
    """Comma-joined, sorted, unique NAMES of editable profile fields - never their values."""
    if not isinstance(value, str) or not value:
        raise ValueError
    names = value.split(",")
    if names != sorted(set(names)) or not set(names) <= PROFILE_FIELD_NAMES:
        raise ValueError
    return value


# key -> validator. Closed vocabularies only; nothing here can carry a person's data.
FIELDS: dict[str, Callable[[Any], Any]] = {
    "role": _role,  # a role code (``invalid`` when the caller's code was not a valid one)
    "change": _enum("grant", "revoke", "invalid"),
    "via": _enum("system", "default_on_login"),
    "why": _enum(
        "no_permission",
        "approval_required",
        "system_not_allowed",
        "role_missing",
        "not_distinct",
        "self_target",
        "invalidchangerequest",
        "nochange",
        "approval_no_permission",
        "approval_not_distinct",
        "direct_grant_denied",
        "direct_revoke_denied",
        "request_denied",
        "self_elevation",
    ),
    "scope": _enum("otp_request"),
    "reason": _enum("phone_locked", "resend_cooldown", "phone_daily_cap", "ip_hourly_cap"),
    "action": _enum("session_revoked"),
    "attempts": _counter,
    "changed_fields": _field_names,
    "grant_id": _uuid,
    "request_id": _uuid,
    "requested_by": _uuid,
    "session_id": _uuid,
}


def sanitize(data: Any, *, label: str = "metadata") -> dict[str, Any]:
    """Return a validated, JSON-safe copy or raise ``AuditValidationError``."""
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise AuditValidationError(f"{label} must be an object")
    clean: dict[str, Any] = {}
    for key, value in data.items():
        validator = FIELDS.get(key) if isinstance(key, str) else None
        if validator is None:
            raise AuditValidationError(f"{label} has a key that is not allowlisted")
        try:
            clean[key] = validator(value)
        except (ValueError, TypeError) as exc:
            raise AuditValidationError(f"{label}[{key}] has a value outside its allowlist") from exc
    if len(json.dumps(clean, ensure_ascii=False).encode()) > MAX_JSON_BYTES:
        raise AuditValidationError(f"{label} is too large")
    return clean
