"""Test helpers for RBAC (direct ORM is fine in tests; production code goes through services)."""

import uuid

from django.utils import timezone

from apps.identity.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.rbac.services.seed import seed_catalog

_counter = iter(range(10**9))


def make_user(phone=None) -> User:
    n = next(_counter)
    return User.objects.create(phone_e164=phone or f"+98912{n:07d}")


def seed():
    return seed_catalog()


def grant_direct(user, role_code, *, organization_id=None, revoked=False):
    role = Role.objects.get(code=role_code)
    now = timezone.now()
    return UserRole.objects.create(
        user=user,
        role=role,
        organization_id=organization_id,
        granted_at=now,
        revoked_at=now if revoked else None,
    )


def role_with_permissions(code, perm_codes, scope="platform") -> Role:
    """A test-only role carrying ``perm_codes`` (so authorisation can be exercised without
    putting any grant in the production catalog)."""
    role, _ = Role.objects.get_or_create(code=code, defaults={"name": code, "scope": scope})
    for pc in perm_codes:
        perm, _ = Permission.objects.get_or_create(code=pc)
        RolePermission.objects.get_or_create(role=role, permission=perm)
    return role


def make_actor(perm_codes, *, role_code=None) -> User:
    """A user who actively holds a test role with the given permissions."""
    user = make_user()
    code = role_code or f"t_{uuid.uuid4().hex[:8]}"
    role_with_permissions(code, perm_codes)
    grant_direct(user, code)
    return user
