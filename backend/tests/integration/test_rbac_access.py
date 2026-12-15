"""RBAC authorisation in the SERVICE layer: matrix, IDOR, privilege escalation, concurrency."""

import logging
import threading
import uuid
from datetime import timedelta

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


def test_only_super_admin_holds_role_management_permissions_and_nothing_else():
    perms = {p for p in catalog.PERMISSIONS if p.startswith("rbac.role.")}
    for code in (catalog.PRIVILEGED_ROLE_CODES - {"super_admin"}) | {"client", "expert"}:
        user = make_user()
        grant_direct(user, code)
        assert not any(access.has_permission(user.id, p) for p in perms), code
    boss = make_user()
    grant_direct(boss, "super_admin")
    assert all(access.has_permission(boss.id, p) for p in perms)
    assert access.has_permission(boss.id, "documents.credential.review") is False  # no bypass
    assert access.has_permission(boss.id, "finance.withdrawal.decide") is False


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
def test_privileged_roles_cannot_be_granted_directly_not_even_by_an_authorised_actor(role):
    boss, target = make_actor(["rbac.role.grant"]), make_user()
    for who in (target, boss):  # another user, and self-elevation
        with pytest.raises(access.ApprovalRequired):
            access.assign_role(actor_id=boss.id, target_user_id=who.id, role_code=role)
    assert role not in access.active_role_codes(target.id)
    assert role not in access.active_role_codes(boss.id)


@pytest.mark.parametrize("role", ["verifier", "finance_admin", "super_admin"])
def test_privileged_roles_cannot_be_revoked_directly(role):
    boss, target = make_actor(["rbac.role.revoke"]), make_user()
    grant_direct(target, role)
    with pytest.raises(access.ApprovalRequired):
        access.revoke_role(actor_id=boss.id, target_user_id=target.id, role_code=role)
    assert role in access.active_role_codes(target.id)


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


# ------------------------------------------------------------------ P-24 two-person control
def _admin():
    """A real seeded super_admin (holds rbac.role.read/grant/revoke through the catalog)."""
    user = make_user()
    grant_direct(user, "super_admin")
    return user


def _request(actor, target, role="verifier", action="grant"):
    return access.request_privileged_change(
        actor_id=actor.id, target_user_id=target.id, role_code=role, action=action
    )


def test_two_distinct_super_admins_can_grant_a_privileged_role():
    a1, a2, target = _admin(), _admin(), make_user()
    req = _request(a1, target)
    assert req.created and "verifier" not in access.active_role_codes(target.id)  # not yet
    access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)
    assert access.active_role_codes(target.id) == ["verifier"]
    row = UserRole.objects.get(user=target, role__code="verifier")
    assert row.granted_by_id == a1.id and row.revoked_at is None
    from apps.rbac.models import RoleChangeRequest

    stored = RoleChangeRequest.objects.get(id=req.request_id)
    assert stored.status == "executed" and stored.approved_by_id == a2.id  # approver = caller


def test_request_needs_the_permission_and_forbids_self_target():
    a1, target = _admin(), make_user()
    with pytest.raises(access.AccessDenied):
        _request(make_user(), target)  # no permission
    with pytest.raises(access.AccessDenied):
        _request(make_actor(["rbac.role.read"]), target)
    with pytest.raises(access.AccessDenied):
        _request(a1, a1)  # self-elevation
    with pytest.raises(access.AccessDenied):
        access.request_privileged_change(
            actor_id=None, target_user_id=target.id, role_code="verifier", action="grant"
        )
    assert access.active_role_codes(a1.id) == ["super_admin"]


def test_request_rejects_non_privileged_unknown_or_pointless_changes():
    a1, target = _admin(), make_user()
    with pytest.raises(access.NotPrivilegedRole):
        _request(a1, target, role="client")
    with pytest.raises(access.UnknownRole):
        _request(a1, target, role="ghost")
    with pytest.raises(access.InvalidChangeRequest):
        _request(a1, target, action="delete")
    with pytest.raises(access.NoChange):
        _request(a1, target, action="revoke")  # target does not hold it
    grant_direct(target, "verifier")
    with pytest.raises(access.NoChange):
        _request(a1, target)  # already held
    with pytest.raises(access.UnknownUser):
        access.request_privileged_change(
            actor_id=a1.id, target_user_id=uuid.uuid4(), role_code="verifier", action="grant"
        )


def test_pending_request_is_idempotent():
    a1, target = _admin(), make_user()
    first, again = _request(a1, target), _request(_admin(), target)
    assert first.created and not again.created and first.request_id == again.request_id


def test_approver_must_differ_from_requester_and_target_and_hold_permission():
    a1, a2, target = _admin(), _admin(), make_user()
    req = _request(a1, target)
    for bad in (a1, target, make_user(), make_actor(["rbac.role.read"])):
        with pytest.raises(access.AccessDenied):
            access.approve_privileged_change(approver_id=bad.id, request_id=req.request_id)
    with pytest.raises(access.AccessDenied):
        access.approve_privileged_change(approver_id=None, request_id=req.request_id)
    assert "verifier" not in access.active_role_codes(target.id)
    access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)  # still pending


def test_a_target_holding_permission_cannot_approve_their_own_elevation():
    a1, target_admin = _admin(), make_actor(["rbac.role.grant"])
    req = _request(a1, target_admin)
    with pytest.raises(access.AccessDenied):
        access.approve_privileged_change(approver_id=target_admin.id, request_id=req.request_id)


def test_requester_who_lost_authority_cannot_have_the_request_executed():
    a1, a2, target = _admin(), _admin(), make_user()
    req = _request(a1, target)
    UserRole.objects.filter(user=a1).update(revoked_at=timezone.now())
    with pytest.raises(access.AccessDenied):
        access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)
    assert "verifier" not in access.active_role_codes(target.id)


def test_expired_unknown_or_already_executed_requests_are_refused():
    from apps.rbac.models import RoleChangeRequest

    a1, a2, target = _admin(), _admin(), make_user()
    req = _request(a1, target)
    RoleChangeRequest.objects.filter(id=req.request_id).update(expires_at=timezone.now())
    with pytest.raises(access.InvalidChangeRequest):
        access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)
    with pytest.raises(access.InvalidChangeRequest):
        access.approve_privileged_change(approver_id=a2.id, request_id=uuid.uuid4())


def test_executed_request_cannot_be_replayed():
    a1, a2, target = _admin(), _admin(), make_user()
    req = _request(a1, target)
    access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)
    with pytest.raises(access.InvalidChangeRequest):
        access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)


def test_privileged_revoke_also_needs_two_people_and_keeps_history():
    a1, a2, target = _admin(), _admin(), make_user()
    grant_direct(target, "finance_admin")
    req = _request(a1, target, role="finance_admin", action="revoke")
    assert "finance_admin" in access.active_role_codes(target.id)  # request alone changes nothing
    with pytest.raises(access.AccessDenied):
        access.approve_privileged_change(approver_id=a1.id, request_id=req.request_id)
    access.approve_privileged_change(approver_id=a2.id, request_id=req.request_id)
    assert access.active_role_codes(target.id) == []
    assert UserRole.objects.filter(user=target, role__code="finance_admin").count() == 1  # kept


def test_super_admin_can_still_grant_non_privileged_roles_alone():
    boss, target = _admin(), make_user()
    access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
    assert access.active_role_codes(target.id) == ["expert"]


@pytest.mark.django_db(transaction=True)
def test_two_approvers_racing_execute_the_change_exactly_once():
    seed()
    a1, a2, a3, target = _admin(), _admin(), _admin(), make_user()
    req = _request(a1, target)
    results, barrier = [], threading.Barrier(2)

    def worker(approver):
        try:
            barrier.wait(10)
            results.append(
                access.approve_privileged_change(approver_id=approver.id, request_id=req.request_id)
            )
        except Exception as exc:
            results.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker, args=(a,)) for a in (a2, a3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    errors = [r for r in results if isinstance(r, Exception)]
    assert len(errors) == 1 and isinstance(errors[0], access.InvalidChangeRequest), results
    assert UserRole.objects.filter(user=target, role__code="verifier", revoked_at=None).count() == 1


# ------------------------------------------------------------------ P-23 default client role
def test_default_client_role_is_created_once_by_the_system():
    user = make_user()
    assert access.ensure_default_client_role(user.id) is True
    assert access.ensure_default_client_role(user.id) is False  # idempotent
    row = UserRole.objects.get(user=user)
    assert row.role.code == "client" and row.granted_by_id is None
    assert access.active_role_codes(user.id) == ["client"]


def test_default_client_role_is_never_regranted_after_revocation():
    user = make_user()
    access.ensure_default_client_role(user.id)
    UserRole.objects.filter(user=user).update(revoked_at=timezone.now())
    assert access.ensure_default_client_role(user.id) is False
    assert access.active_role_codes(user.id) == []
    assert UserRole.objects.filter(user=user).count() == 1


def test_default_client_role_repairs_a_user_with_no_grant_and_ignores_other_roles():
    user = make_user()
    grant_direct(user, "expert")  # has some other role but never client
    assert access.ensure_default_client_role(user.id) is True
    assert access.active_role_codes(user.id) == ["client", "expert"]


def test_default_client_role_when_roles_are_not_seeded_does_not_raise(caplog):
    Role.objects.filter(code="client").delete()  # client carries no permissions
    user = make_user()
    with caplog.at_level(logging.ERROR):
        assert access.ensure_default_client_role(user.id) is False
    assert "rbac_default_role_missing" in caplog.text and UserRole.objects.count() == 0


def test_default_client_role_garbage_user_is_a_noop():
    assert access.ensure_default_client_role(None) is False
    assert access.ensure_default_client_role("nope") is False


@pytest.mark.django_db(transaction=True)
def test_concurrent_default_assignment_creates_exactly_one_grant():
    seed()
    user = make_user()
    results, barrier = [], threading.Barrier(8)

    def worker():
        try:
            barrier.wait(10)
            results.append(access.ensure_default_client_role(user.id))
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
    assert results.count(True) == 1
    assert UserRole.objects.filter(user=user, role__code="client").count() == 1


# ---- expired requests (review blocker) ----
def test_expired_pending_request_is_closed_and_a_fresh_request_can_be_made():
    from apps.rbac.models import RoleChangeRequest

    a1, a2, target = _admin(), _admin(), make_user()
    first = _request(a1, target)
    RoleChangeRequest.objects.filter(id=first.request_id).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )
    second = _request(a1, target)  # same target/role/action after the TTL
    assert second.created and second.request_id != first.request_id
    old = RoleChangeRequest.objects.get(id=first.request_id)
    assert old.status == "expired" and old.decided_at is not None and old.approved_by_id is None
    with pytest.raises(access.InvalidChangeRequest):  # the stale one can never run
        access.approve_privileged_change(approver_id=a2.id, request_id=first.request_id)
    assert "verifier" not in access.active_role_codes(target.id)
    access.approve_privileged_change(approver_id=a2.id, request_id=second.request_id)
    assert access.active_role_codes(target.id) == ["verifier"]
    assert RoleChangeRequest.objects.filter(target_user=target).count() == 2  # history kept


def test_a_live_pending_request_is_not_closed_by_a_new_request_and_stays_idempotent():
    from apps.rbac.models import RoleChangeRequest

    a1, target = _admin(), make_user()
    first = _request(a1, target)
    again = _request(a1, target)
    assert not again.created and again.request_id == first.request_id
    assert RoleChangeRequest.objects.get(id=first.request_id).status == "pending"


def test_only_the_pending_uniqueness_is_treated_as_idempotency(monkeypatch):
    from django.db import IntegrityError

    from apps.rbac.models import RoleChangeRequest

    a1, target = _admin(), make_user()

    def other_integrity_error(**kwargs):
        raise IntegrityError("some other integrity problem")

    monkeypatch.setattr(RoleChangeRequest.objects, "create", other_integrity_error)
    with pytest.raises(IntegrityError):
        _request(a1, target)  # must NOT be swallowed as "request already exists"


@pytest.mark.django_db(transaction=True)
def test_simultaneous_requests_after_expiry_create_exactly_one_new_pending():
    from apps.rbac.models import RoleChangeRequest

    seed()
    a1, a2, target = _admin(), _admin(), make_user()
    first = _request(a1, target)
    RoleChangeRequest.objects.filter(id=first.request_id).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )
    results, barrier = [], threading.Barrier(2)

    def worker(actor):
        try:
            barrier.wait(10)
            results.append(_request(actor, target))
        except Exception as exc:
            results.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker, args=(a,)) for a in (a1, a2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert not [r for r in results if isinstance(r, Exception)], results
    assert len({r.request_id for r in results}) == 1 and sum(r.created for r in results) == 1
    live = RoleChangeRequest.objects.filter(target_user=target, status="pending")
    assert live.count() == 1 and live.get().id != first.request_id
