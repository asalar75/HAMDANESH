"""RBAC authorisation in the SERVICE layer: matrix, IDOR, privilege escalation, concurrency."""

import logging
import threading
import uuid

import pytest
from django.db import connections
from django.utils import timezone

from apps.rbac.models import Role, UserRole
from apps.rbac.services import access, catalog
from tests.rbac_helpers import (
    grant_direct,
    make_actor,
    make_user,
    role_with_permissions,
    seed,
)

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


@pytest.fixture(autouse=True)
def _seed():
    seed()


# ------------------------------------------------------------------ has_permission matrix
def test_permission_matrix_allowed_and_denied():
    holder = make_actor(["rbac.role.read"])
    nobody = make_user()
    assert access.has_permission(holder.id, "rbac.role.read") is True
    assert access.has_permission(holder.id, "rbac.role.grant") is False  # not carried
    assert access.has_permission(nobody.id, "rbac.role.read") is False  # no role at all


@pytest.mark.parametrize("anon", [None, "", "not-a-uuid", 0, object()])
def test_anonymous_or_garbage_user_is_denied(anon):
    assert access.has_permission(anon, "rbac.role.read") is False
    assert access.active_role_codes(anon) == []


def test_unknown_or_malformed_permission_is_denied():
    holder = make_actor(["rbac.role.read"])
    for code in ["nope.nope.nope", "rbac.role.*", "*", "", "rbac.role", None, 5]:
        assert access.has_permission(holder.id, code) is False


def test_unknown_user_id_is_denied():
    assert access.has_permission(uuid.uuid4(), "rbac.role.read") is False


def test_revoked_role_grants_nothing():
    holder = make_actor(["rbac.role.read"])
    UserRole.objects.filter(user=holder).update(revoked_at=timezone.now())
    assert access.has_permission(holder.id, "rbac.role.read") is False
    assert access.active_role_codes(holder.id) == []


def test_scope_mismatch_organization_vs_platform():
    org = uuid.uuid4()
    holder = make_user()
    role_with_permissions("t_scoped", ["rbac.role.read"])
    grant_direct(holder, "t_scoped")  # platform-wide grant
    assert access.has_permission(holder.id, "rbac.role.read") is True
    assert access.has_permission(holder.id, "rbac.role.read", organization_id=org) is False
    org_holder = make_user()
    grant_direct(org_holder, "t_scoped", organization_id=org)
    assert access.has_permission(org_holder.id, "rbac.role.read") is False  # org grant != platform
    assert access.has_permission(org_holder.id, "rbac.role.read", organization_id=org) is True
    assert (
        access.has_permission(org_holder.id, "rbac.role.read", organization_id=uuid.uuid4())
        is False
    )


def test_seeded_roles_have_no_implicit_permissions_super_admin_included():
    for code in catalog.PRIVILEGED_ROLE_CODES | {"client", "expert"}:
        user = make_user()
        grant_direct(user, code)
        for perm in catalog.PERMISSIONS:
            assert access.has_permission(user.id, perm) is False, (code, perm)


def test_require_permission_raises_access_denied():
    with pytest.raises(access.AccessDenied):
        access.require_permission(make_user().id, "rbac.role.read")
    holder = make_actor(["rbac.role.read"])
    access.require_permission(holder.id, "rbac.role.read")  # no exception


# ------------------------------------------------------------------ active roles
def test_active_role_codes_are_only_active_distinct_and_sorted():
    user = make_user()
    grant_direct(user, "expert")
    grant_direct(user, "client")
    grant_direct(user, "verifier", revoked=True)
    grant_direct(user, "client", organization_id=uuid.uuid4())  # duplicate code via another org
    assert access.active_role_codes(user.id) == ["client", "expert"]


def test_roles_of_idor_self_allowed_other_denied_without_permission():
    a, b = make_user(), make_user()
    grant_direct(a, "client")
    grant_direct(b, "expert")
    assert access.roles_of(actor_id=a.id, target_user_id=a.id) == ["client"]
    with pytest.raises(access.AccessDenied):
        access.roles_of(actor_id=a.id, target_user_id=b.id)
    reader = make_actor(["rbac.role.read"])
    assert access.roles_of(actor_id=reader.id, target_user_id=b.id) == ["expert"]
    with pytest.raises(access.AccessDenied):
        access.roles_of(actor_id=None, target_user_id=b.id)


# ------------------------------------------------------------------ assign / revoke
def test_assign_requires_the_grant_permission_in_the_service_layer():
    target = make_user()
    for actor in (make_user(), make_actor(["rbac.role.read"]), make_actor(["rbac.role.revoke"])):
        with pytest.raises(access.AccessDenied):
            access.assign_role(actor_id=actor.id, target_user_id=target.id, role_code="client")
    assert UserRole.objects.filter(user=target).count() == 0
    with pytest.raises(access.AccessDenied):
        access.assign_role(actor_id=None, target_user_id=target.id, role_code="client")


def test_assign_records_granted_by_and_is_idempotent():
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    first = access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
    again = access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
    assert first.created and not again.created and first.grant_id == again.grant_id
    grant = UserRole.objects.get(id=first.grant_id)
    assert grant.granted_by_id == admin.id and grant.revoked_at is None
    assert access.active_role_codes(target.id) == ["expert"]


@pytest.mark.parametrize("role", ["verifier", "finance_admin", "super_admin"])
def test_nobody_can_self_grant_a_privileged_role(role):
    admin = make_actor(["rbac.role.grant"])
    with pytest.raises(access.AccessDenied):
        access.assign_role(actor_id=admin.id, target_user_id=admin.id, role_code=role)
    assert role not in access.active_role_codes(admin.id)


def test_privileged_role_can_be_granted_to_another_user_by_an_authorised_actor():
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="verifier")
    assert access.active_role_codes(target.id) == ["verifier"]


@pytest.mark.parametrize("code", ["org_admin", "moderator", "support_agent", "ghost", ""])
def test_unknown_and_future_roles_cannot_be_assigned(code):
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    with pytest.raises(access.UnknownRole):
        access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code=code)


def test_platform_role_with_organization_is_rejected():
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    with pytest.raises(access.InvalidScope):
        access.assign_role(
            actor_id=admin.id,
            target_user_id=target.id,
            role_code="client",
            organization_id=uuid.uuid4(),
        )


def test_assign_to_unknown_user_fails_without_creating_anything():
    admin = make_actor(["rbac.role.grant"])
    before = UserRole.objects.count()
    with pytest.raises(access.UnknownUser):
        access.assign_role(actor_id=admin.id, target_user_id=uuid.uuid4(), role_code="client")
    assert UserRole.objects.count() == before


def test_revoke_requires_permission_keeps_history_and_allows_regrant():
    admin, target = make_actor(["rbac.role.grant", "rbac.role.revoke"]), make_user()
    grant = access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
    with pytest.raises(access.AccessDenied):
        access.revoke_role(actor_id=make_user().id, target_user_id=target.id, role_code="expert")
    assert access.active_role_codes(target.id) == ["expert"]  # denied revoke changed nothing
    assert access.revoke_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
    assert access.active_role_codes(target.id) == []
    row = UserRole.objects.get(id=grant.grant_id)
    assert row.revoked_at is not None  # row kept
    assert not access.revoke_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
    regrant = access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
    assert regrant.created and regrant.grant_id != grant.grant_id
    assert UserRole.objects.filter(user=target).count() == 2


def test_revoke_only_touches_the_named_user_and_role():
    admin = make_actor(["rbac.role.revoke"])
    a, b = make_user(), make_user()
    grant_direct(a, "client")
    grant_direct(a, "expert")
    grant_direct(b, "client")
    access.revoke_role(actor_id=admin.id, target_user_id=a.id, role_code="client")
    assert access.active_role_codes(a.id) == ["expert"]
    assert access.active_role_codes(b.id) == ["client"]


def test_permission_holder_loses_access_immediately_when_revoked():
    holder = make_actor(["rbac.role.read"])
    admin = make_actor(["rbac.role.revoke"])
    role_code = Role.objects.filter(user_grants__user=holder).values_list("code", flat=True).get()
    assert access.has_permission(holder.id, "rbac.role.read")
    access.revoke_role(actor_id=admin.id, target_user_id=holder.id, role_code=role_code)
    assert not access.has_permission(holder.id, "rbac.role.read")


# ------------------------------------------------------------------ system grant
def test_system_grant_is_explicit_logged_and_has_no_fake_actor(caplog):
    target = make_user()
    with caplog.at_level(logging.WARNING):
        result = access.assign_role_as_system(
            target_user_id=target.id, role_code="client", reason="unit-test"
        )
    row = UserRole.objects.get(id=result.grant_id)
    assert row.granted_by_id is None  # no invented user id
    assert "kind=role_granted_system" in caplog.text and "reason=unit-test" in caplog.text


@pytest.mark.parametrize("role", ["verifier", "finance_admin", "super_admin", "org_admin", "ghost"])
def test_system_grant_never_gives_privileged_or_unknown_roles(role):
    target = make_user()
    with pytest.raises(access.AccessDenied):
        access.assign_role_as_system(target_user_id=target.id, role_code=role, reason="x")
    assert UserRole.objects.filter(user=target).count() == 0


def test_system_grant_requires_a_reason():
    target = make_user()
    for reason in ("", "   ", None):
        with pytest.raises(access.AccessDenied):
            access.assign_role_as_system(
                target_user_id=target.id, role_code="client", reason=reason
            )


def test_security_events_never_contain_phone_numbers(caplog):
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    with caplog.at_level(logging.WARNING):
        access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="client")
        with pytest.raises(access.AccessDenied):
            access.assign_role(actor_id=target.id, target_user_id=target.id, role_code="client")
    assert "+98" not in caplog.text and "role_granted" in caplog.text


# ------------------------------------------------------------------ concurrency
@pytest.mark.django_db(transaction=True)
def test_concurrent_assignment_creates_exactly_one_active_grant():
    seed()
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    results, barrier = [], threading.Barrier(8)

    def worker():
        try:
            barrier.wait(10)
            results.append(
                access.assign_role(actor_id=admin.id, target_user_id=target.id, role_code="expert")
            )
        except Exception as exc:
            results.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert not [r for r in results if isinstance(r, Exception)], results
    assert sum(1 for r in results if r.created) == 1
    assert UserRole.objects.filter(user=target, revoked_at__isnull=True).count() == 1
