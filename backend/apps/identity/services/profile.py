"""Own-profile read/update (M2.6). docs/API.md §9.2, docs/DATABASE.md §2.

Authorization model: the ONLY identity this module acts on is the authenticated caller's
(``user_id`` comes from the verified access token, never from a request field), so there is no
object-level lookup an attacker could redirect (no IDOR surface). Updates accept an explicit
allowlist of fields; anything else is refused here too (defence in depth behind the serializer).
"""

from __future__ import annotations

import uuid
from typing import Any

from django.db import transaction

from apps.common.contracts import audit as audit_port
from apps.identity.models import User
from apps.rbac.services import access as rbac_access

from .sessions import RESTRICTED, AccountRestricted

# Closed list of user-editable columns. country_code, avatar_file_id, status, roles, phone... are
# deliberately NOT editable (docs/prompts/PHASE-02-EXECUTION-M2.6.md).
EDITABLE_FIELDS = ("display_name", "first_name", "last_name", "bio", "locale", "timezone")
AUDIT_ACTION = "identity.profile.update"


class ProfileError(Exception):
    pass


class ForbiddenField(ProfileError):
    """A change set contained a field that is not user-editable (programming error/abuse)."""


class UserNotFound(ProfileError):
    pass


def read_profile(user: User) -> dict[str, Any]:
    """The closed response shape. Never includes the raw phone, status, is_staff or login data."""
    return {
        "id": str(user.id),
        "display_name": user.display_name,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "bio": user.bio,
        "locale": user.locale,
        "timezone": user.timezone,
        "country_code": user.country_code,
        "phone_verified": user.phone_verified_at is not None,
        "roles": rbac_access.active_role_codes(user.id),
        "created_at": user.created_at,
    }


def update_profile(*, user_id: uuid.UUID, changes: dict[str, Any]) -> tuple[User, list[str]]:
    """Apply ``changes`` to the caller's own row. Returns ``(user, changed_field_names)``.

    One transaction: row lock, diff, write, and the strict audit event commit or roll back
    together (a failed audit write undoes the change). A request that changes nothing writes
    neither a row nor an event.
    """
    unknown = set(changes) - set(EDITABLE_FIELDS)
    if unknown:
        raise ForbiddenField()  # never echo field names/values from here
    with transaction.atomic():
        user = User.objects.select_for_update().filter(id=user_id).first()
        if user is None:
            raise UserNotFound()
        if user.status in RESTRICTED or user.deleted_at is not None:
            raise AccountRestricted()
        changed = sorted(f for f, v in changes.items() if getattr(user, f) != v)
        if not changed:
            return user, []
        for field in changed:
            setattr(user, field, changes[field])
        user.save(update_fields=[*changed, "updated_at"])
        audit_port.emit_audit_event(
            audit_port.AuditEventData(
                action=AUDIT_ACTION,
                outcome="success",
                actor_user_id=user.id,
                target_type="user",
                target_id=user.id,
                metadata={"changed_fields": ",".join(changed)},  # names only, never values
            ),
            strict=True,
        )
    return user, changed
