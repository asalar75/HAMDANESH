"""The explicit, stable role/permission catalog (docs/DATABASE.md §3; docs/SECURITY.md §4).

Rules (M2.4): no wildcard codes; permissions exist only for operations that are implemented or
named by the contract for this module; a role gets a grant only when the docs justify it
(least privilege). Roles ``org_admin``, ``moderator`` and ``support_agent`` are FUTURE roles
(DATABASE.md §3) and are deliberately NOT seeded in the MVP.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PERMISSION_CODE_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")


@dataclass(frozen=True)
class RoleDef:
    code: str
    name: str
    scope: str  # platform | organization
    privileged: bool = False  # never self-service / automatic; needs an explicit authorised grant


ROLES: tuple[RoleDef, ...] = (
    RoleDef("client", "مراجع", "platform"),
    RoleDef("expert", "متخصص", "platform"),
    RoleDef("verifier", "بررسی‌کنندهٔ مدارک", "platform", privileged=True),
    RoleDef("finance_admin", "مدیر مالی", "platform", privileged=True),
    RoleDef("super_admin", "مدیر ارشد", "platform", privileged=True),
)
FUTURE_ROLE_CODES = ("org_admin", "moderator", "support_agent")  # defined by contract, not seeded

PRIVILEGED_ROLE_CODES = frozenset(r.code for r in ROLES if r.privileged)
# Roles the *system* (no human actor) may assign explicitly. Never a privileged role.
SYSTEM_ASSIGNABLE_ROLE_CODES = frozenset({"client", "expert"})

PERMISSIONS: dict[str, str] = {
    "rbac.role.read": "مشاهدهٔ نقش‌های فعال کاربران دیگر",
    "rbac.role.grant": "اعطای نقش به کاربر",
    "rbac.role.revoke": "لغو نقش کاربر",
    # M2.5: defined but granted to NO role until the owner decides (open question for M2.8).
    "audit.security_event.resolve": "رفع/بستن رویداد امنیتی",
}

# (role_code, permission_code). Owner decision P-24 (2026-12-14): ONLY super_admin holds the three
# role-management permissions. Nothing else is granted; super_admin has no wildcard or bypass,
# and privileged-role changes additionally need a second, distinct approver (services.access).
ROLE_PERMISSION_GRANTS: tuple[tuple[str, str], ...] = (
    ("super_admin", "rbac.role.read"),
    ("super_admin", "rbac.role.grant"),
    ("super_admin", "rbac.role.revoke"),
)
PRIVILEGED_CHANGE_TTL_SECONDS = 24 * 3600  # a pending two-person request expires after 24 h


def validate_catalog() -> None:
    """Fail loudly on a malformed catalog (used by seed and by tests)."""
    for code in PERMISSIONS:
        if not PERMISSION_CODE_RE.match(code) or "*" in code:
            raise ValueError(f"invalid permission code: {code}")
    role_codes = {r.code for r in ROLES}
    if role_codes & set(FUTURE_ROLE_CODES):
        raise ValueError("future roles must not be seeded")
    if (
        not role_codes >= SYSTEM_ASSIGNABLE_ROLE_CODES
        or SYSTEM_ASSIGNABLE_ROLE_CODES & PRIVILEGED_ROLE_CODES
    ):
        raise ValueError("system-assignable roles must exist and must not be privileged")
    for role_code, perm_code in ROLE_PERMISSION_GRANTS:
        if role_code not in role_codes or perm_code not in PERMISSIONS:
            raise ValueError(f"grant references unknown role/permission: {role_code}/{perm_code}")
