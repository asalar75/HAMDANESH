"""Idempotent, atomic seed of the role/permission catalog (no users, no user grants)."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from django.db import transaction

from apps.rbac.models import Permission, Role, RolePermission

from . import catalog

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SeedResult:
    roles_created: int
    permissions_created: int
    grants_created: int
    drift: tuple[str, ...]  # existing rows whose scope differs from the catalog (never overwritten)


def seed_catalog() -> SeedResult:
    """Create what is missing; never update or delete an existing row (re-runs are no-ops)."""
    catalog.validate_catalog()
    drift: list[str] = []
    with transaction.atomic():  # all or nothing
        roles_created = 0
        roles: dict[str, Role] = {}
        for definition in catalog.ROLES:
            role, created = Role.objects.get_or_create(
                code=definition.code,
                defaults={"name": definition.name, "scope": definition.scope, "is_system": True},
            )
            roles_created += int(created)
            if role.scope != definition.scope:
                drift.append(f"role {role.code}: scope {role.scope!r} != {definition.scope!r}")
            roles[role.code] = role
        permissions_created = 0
        perms: dict[str, Permission] = {}
        for code, description in catalog.PERMISSIONS.items():
            perm, created = Permission.objects.get_or_create(
                code=code, defaults={"description": description}
            )
            permissions_created += int(created)
            perms[code] = perm
        grants_created = 0
        for role_code, perm_code in catalog.ROLE_PERMISSION_GRANTS:
            _, created = RolePermission.objects.get_or_create(
                role=roles[role_code], permission=perms[perm_code]
            )
            grants_created += int(created)
    for line in drift:
        logger.warning("rbac_seed_drift %s", line)
    return SeedResult(roles_created, permissions_created, grants_created, tuple(drift))
