"""rbac_* schema constraints and the idempotent/atomic seed, on real PostgreSQL (M2.4)."""

from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.identity.models import User
from apps.rbac.models import Permission, Role, RolePermission, UserRole
from apps.rbac.services import catalog
from apps.rbac.services import seed as seed_mod
from tests.rbac_helpers import grant_direct, make_user, seed

pytestmark = [pytest.mark.integration, pytest.mark.django_db]

SEEDED = {"client", "expert", "verifier", "finance_admin", "super_admin"}
FUTURE = {"org_admin", "moderator", "support_agent"}


def test_seed_creates_exactly_the_mvp_roles_and_permissions_and_no_users():
    users_before = User.objects.count()
    result = seed()
    assert result.roles_created == 5 and result.permissions_created == len(catalog.PERMISSIONS)
    assert set(Role.objects.values_list("code", flat=True)) == SEEDED
    assert not (set(Role.objects.values_list("code", flat=True)) & FUTURE)
    assert User.objects.count() == users_before  # no bootstrap user / phone / account
    assert UserRole.objects.count() == 0  # no grant to anyone
    assert all(r.is_system and r.scope == "platform" for r in Role.objects.all())


def test_seed_is_idempotent_and_changes_nothing_on_rerun():
    seed()
    snapshot = {
        "roles": list(Role.objects.order_by("code").values()),
        "perms": list(Permission.objects.order_by("code").values()),
        "links": RolePermission.objects.count(),
    }
    for _ in range(3):
        again = seed()
        assert (again.roles_created, again.permissions_created, again.grants_created) == (0, 0, 0)
    assert list(Role.objects.order_by("code").values()) == snapshot["roles"]
    assert list(Permission.objects.order_by("code").values()) == snapshot["perms"]
    assert RolePermission.objects.count() == snapshot["links"]


def test_seed_never_overwrites_existing_rows_and_reports_drift():
    Role.objects.create(code="client", name="دستکاری‌شده", scope="organization")
    result = seed()
    role = Role.objects.get(code="client")
    assert role.name == "دستکاری‌شده" and role.scope == "organization"  # untouched
    assert any("client" in line for line in result.drift)


def test_seed_is_atomic_all_or_nothing(monkeypatch):
    real = Permission.objects.get_or_create
    calls = {"n": 0}

    def boom(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("simulated failure mid-seed")
        return real(*args, **kwargs)

    monkeypatch.setattr(seed_mod.Permission.objects, "get_or_create", boom)
    with pytest.raises(RuntimeError):
        seed()
    assert Role.objects.count() == 0 and Permission.objects.count() == 0


def test_seeded_grants_follow_the_catalog_and_no_role_has_implicit_super_powers():
    seed()
    expected = set(catalog.ROLE_PERMISSION_GRANTS)
    actual = set(RolePermission.objects.values_list("role__code", "permission__code"))
    assert actual == expected
    # P-24: ONLY super_admin holds the three role-management permissions; no wildcard/bypass.
    assert actual == {
        ("super_admin", p) for p in ("rbac.role.read", "rbac.role.grant", "rbac.role.revoke")
    }
    assert not RolePermission.objects.filter(permission__code__contains="*").exists()
    assert not RolePermission.objects.exclude(role__code="super_admin").exists()


def test_catalog_is_valid_and_has_no_wildcards():
    catalog.validate_catalog()
    assert all(catalog.PERMISSION_CODE_RE.match(c) and "*" not in c for c in catalog.PERMISSIONS)
    assert catalog.SYSTEM_ASSIGNABLE_ROLE_CODES.isdisjoint(catalog.PRIVILEGED_ROLE_CODES)
    assert {"verifier", "finance_admin", "super_admin"} <= catalog.PRIVILEGED_ROLE_CODES


@pytest.mark.parametrize("bad", ["a.b", "A.b.c", "a.b.*", "a..c", "a.b.c.d", "*.*.*", "a b.c.d"])
def test_permission_code_format_rejects_malformed_codes(bad):
    assert not catalog.PERMISSION_CODE_RE.match(bad)


# ---------------------------------------------------------------- uniqueness / constraints
def test_role_and_permission_codes_are_unique():
    seed()
    with pytest.raises(IntegrityError), transaction.atomic():
        Role.objects.create(code="client", name="x", scope="platform")
    with pytest.raises(IntegrityError), transaction.atomic():
        Permission.objects.create(code="rbac.role.grant")


def test_role_scope_check_constraint():
    with pytest.raises(IntegrityError), transaction.atomic():
        Role.objects.create(code="weird", name="x", scope="galaxy")


def test_role_permission_pair_is_unique():
    seed()
    role, perm = Role.objects.get(code="client"), Permission.objects.get(code="rbac.role.read")
    RolePermission.objects.create(role=role, permission=perm)
    with pytest.raises(IntegrityError), transaction.atomic():
        RolePermission.objects.create(role=role, permission=perm)


def test_only_one_active_grant_per_user_role_even_without_organization():
    seed()
    user = make_user()
    grant_direct(user, "client")
    with pytest.raises(IntegrityError), transaction.atomic():
        grant_direct(user, "client")  # NULL organization still collides (COALESCE index)


def test_regrant_after_revoke_is_allowed_and_history_is_kept():
    seed()
    user = make_user()
    first = grant_direct(user, "client")
    UserRole.objects.filter(id=first.id).update(revoked_at=timezone.now())
    second = grant_direct(user, "client")
    assert first.id != second.id
    assert UserRole.objects.filter(user=user, role__code="client").count() == 2


def test_active_grants_are_unique_per_organization_id():
    import uuid

    seed()
    user = make_user()
    org_a, org_b = uuid.uuid4(), uuid.uuid4()
    grant_direct(user, "client", organization_id=org_a)
    grant_direct(user, "client", organization_id=org_b)  # different org: allowed
    grant_direct(user, "client")  # platform-wide: allowed
    with pytest.raises(IntegrityError), transaction.atomic():
        grant_direct(user, "client", organization_id=org_a)


def test_revoke_cannot_precede_grant():
    seed()
    user = make_user()
    with pytest.raises(IntegrityError), transaction.atomic():
        UserRole.objects.create(
            user=user,
            role=Role.objects.get(code="client"),
            granted_at=timezone.now(),
            revoked_at=timezone.now() - timedelta(days=1),
        )


# ---------------------------------------------------------------- role change requests (P-24)
def _req(requested_by, target, approved_by=None, status="pending", action="grant"):
    from apps.rbac.models import RoleChangeRequest

    now = timezone.now()
    return RoleChangeRequest.objects.create(
        action=action,
        target_user=target,
        role=Role.objects.get(code="verifier"),
        requested_by=requested_by,
        approved_by=approved_by,
        status=status,
        requested_at=now,
        expires_at=now + timedelta(hours=1),
    )


def test_change_request_db_rejects_requester_equal_target():
    seed()
    a = make_user()
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(a, a)


def test_change_request_db_rejects_approver_equal_requester_or_target():
    seed()
    a, b = make_user(), make_user()
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(a, b, approved_by=a, status="executed")
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(a, b, approved_by=b, status="executed")
    _req(a, b, approved_by=make_user(), status="executed")  # three distinct users: fine


def test_change_request_status_and_approver_must_agree_and_pending_is_unique():
    seed()
    a, b = make_user(), make_user()
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(a, b, approved_by=make_user(), status="pending")
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(a, b, status="executed")
    _req(a, b)
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(make_user(), b)  # a second PENDING grant for the same target/role


def test_expired_status_is_historical_has_no_approver_and_frees_the_pending_slot():
    seed()
    a, b = make_user(), make_user()
    old = _req(a, b, status="expired")
    with pytest.raises(IntegrityError), transaction.atomic():
        _req(a, b, approved_by=make_user(), status="expired")  # expired never has an approver
    fresh = _req(make_user(), b)  # a new pending for the same target/role/action is allowed
    assert old.id != fresh.id


def test_model_state_matches_migrations_and_includes_the_expired_status():
    """Guards against model/migration drift (review: stale `_CHANGE_STATUSES`)."""
    from django.core.management import call_command

    from apps.rbac.models import RoleChangeRequest

    assert RoleChangeRequest.Status.ALL == ("pending", "executed", "expired")
    assert RoleChangeRequest.Status.EXPIRED in RoleChangeRequest.Status.ALL
    check = {c.name: c for c in RoleChangeRequest._meta.constraints}["ck_rbac_change_status"]
    assert set(dict(check.condition.children)["status__in"]) == set(RoleChangeRequest.Status.ALL)
    call_command("makemigrations", "--check", "--dry-run", verbosity=0)  # raises on drift
