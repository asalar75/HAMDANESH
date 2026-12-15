"""RBAC + Identity events are durably audited (success/denied/error) without secrets or PII."""

import json
import logging

import pytest
from django.db import connection

from apps.audit.models import AuditEvent, SecurityEvent
from apps.common.contracts import audit as port
from apps.identity.models import Session, User
from apps.identity.services import otp, ratelimit, sessions
from apps.identity.services.delivery import FakeOtpDelivery
from apps.rbac.models import Role, UserRole
from apps.rbac.services import access
from tests.rbac_helpers import make_actor, make_user, seed

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
PHONE = "+989121234567"


@pytest.fixture(autouse=True)
def _seed(otp_env):
    seed()


def events(action=None, outcome=None):
    qs = AuditEvent.objects.all()
    if action:
        qs = qs.filter(action=action)
    if outcome:
        qs = qs.filter(outcome=outcome)
    return list(qs)


def dump() -> str:
    with connection.cursor() as cur:
        cur.execute(
            "SELECT coalesce(string_agg(row_to_json(t)::text,' '),'') FROM audit_events t "
            "UNION ALL SELECT coalesce(string_agg(row_to_json(t)::text,' '),'') "
            "FROM audit_security_events t"
        )
        return " ".join(r[0] for r in cur.fetchall())


# ------------------------------------------------------------------ rbac grant/revoke
def test_grant_and_revoke_success_events_carry_actor_roles_snapshot():
    boss = make_actor(["rbac.role.grant", "rbac.role.revoke"], role_code="t_mgr")
    target = make_user()
    access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
    (grant,) = events("rbac.role.grant", "success")
    assert grant.actor_user_id == boss.id and grant.target_id == target.id
    assert grant.actor_roles == ["t_mgr"] and grant.target_type == "user"
    assert grant.metadata["role"] == "expert"
    assert access.revoke_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
    (rev,) = events("rbac.role.revoke", "success")
    assert rev.metadata == {"role": "expert"} and rev.target_id == target.id


def test_idempotent_noops_write_no_duplicate_events():
    boss = make_actor(["rbac.role.grant", "rbac.role.revoke"])
    target = make_user()
    for _ in range(3):
        access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
    assert len(events("rbac.role.grant", "success")) == 1
    assert access.revoke_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
    assert not access.revoke_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
    assert len(events("rbac.role.revoke", "success")) == 1


def test_denied_events_for_missing_permission_and_direct_privileged_changes():
    nobody, target = make_user(), make_user()
    with pytest.raises(access.AccessDenied):
        access.assign_role(actor_id=nobody.id, target_user_id=target.id, role_code="expert")
    with pytest.raises(access.AccessDenied):
        access.revoke_role(actor_id=nobody.id, target_user_id=target.id, role_code="expert")
    boss = make_actor(["rbac.role.grant", "rbac.role.revoke"])
    with pytest.raises(access.ApprovalRequired):
        access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="super_admin")
    with pytest.raises(access.ApprovalRequired):
        access.revoke_role(actor_id=boss.id, target_user_id=target.id, role_code="super_admin")
    whys = sorted(e.metadata["why"] for e in events(outcome="denied"))
    assert whys == ["approval_required", "approval_required", "no_permission", "no_permission"]
    assert not events(outcome="success")
    assert SecurityEvent.objects.filter(kind="privilege_change", severity="warning").count() == 2
    assert not UserRole.objects.filter(user=target).exists()


def test_system_grant_and_default_client_role_events():
    user = make_user()
    assert access.ensure_default_client_role(user.id)
    assert not access.ensure_default_client_role(user.id)
    (e,) = events("rbac.role.grant", "success")
    assert (
        e.actor_user_id is None
        and e.actor_roles is None
        and e.metadata["via"] == "default_on_login"
    )
    with pytest.raises(access.AccessDenied):
        access.assign_role_as_system(target_user_id=user.id, role_code="super_admin", reason="x")
    (d,) = events("rbac.role.grant", "denied")
    assert d.metadata["why"] == "system_not_allowed"


def test_missing_default_role_is_an_error_event_and_login_still_works():
    Role.objects.filter(code="client").delete()
    user = make_user()
    assert access.ensure_default_client_role(user.id) is False
    (e,) = events("rbac.role.grant", "error")
    assert e.metadata["why"] == "role_missing" and e.target_id == user.id


# ------------------------------------------------------------------ privileged two-person flow
def test_two_person_flow_is_fully_audited_in_all_outcomes():
    a = make_actor(["rbac.role.grant", "rbac.role.revoke"])
    b = make_actor(["rbac.role.grant", "rbac.role.revoke"])
    target = make_user()
    req = access.request_privileged_change(
        actor_id=a.id, target_user_id=target.id, role_code="verifier", action="grant"
    )
    (r,) = events("rbac.role_change.request", "success")
    assert r.metadata["request_id"] == str(req.request_id) and r.actor_user_id == a.id
    # denied approvals are recorded AFTER the transaction rolled back (not lost with it)
    with pytest.raises(access.AccessDenied):
        access.approve_privileged_change(approver_id=a.id, request_id=req.request_id)
    with pytest.raises(access.AccessDenied):
        access.approve_privileged_change(approver_id=make_user().id, request_id=req.request_id)
    den = events("rbac.role_change.approve", "denied")
    assert sorted(e.metadata["why"] for e in den) == ["no_permission", "not_distinct"]
    assert not UserRole.objects.filter(user=target, role__code="verifier").exists()
    access.approve_privileged_change(approver_id=b.id, request_id=req.request_id)
    (ok,) = events("rbac.role_change.approve", "success")
    assert ok.actor_user_id == b.id and ok.target_id == target.id
    assert ok.metadata["requested_by"] == str(a.id) and ok.metadata["role"] == "verifier"
    with pytest.raises(access.InvalidChangeRequest):
        access.approve_privileged_change(approver_id=b.id, request_id=req.request_id)
    (err,) = events("rbac.role_change.approve", "error")
    assert err.metadata["why"] == "invalidchangerequest"
    kinds = SecurityEvent.objects.filter(kind="privilege_change")
    assert kinds.filter(severity="info").count() == 1


def test_denied_request_and_self_elevation_events():
    a = make_actor(["rbac.role.grant"])
    with pytest.raises(access.AccessDenied):
        access.request_privileged_change(
            actor_id=a.id, target_user_id=a.id, role_code="verifier", action="grant"
        )
    with pytest.raises(access.AccessDenied):
        access.request_privileged_change(
            actor_id=make_user().id, target_user_id=a.id, role_code="verifier", action="grant"
        )
    assert sorted(e.metadata["why"] for e in events("rbac.role_change.request", "denied")) == [
        "no_permission",
        "self_target",
    ]
    assert SecurityEvent.objects.filter(severity="critical", kind="privilege_change").count() == 1


# ------------------------------------------------------------------ fail-closed / no masking
class _Broken:
    def audit_event(self, data):
        raise RuntimeError("db down: secret-connection-string")

    def security_event(self, data):
        raise RuntimeError("db down")


def test_audit_failure_aborts_a_sensitive_success_but_never_masks_a_denial(caplog):
    caplog.set_level(logging.WARNING)
    old = port.get_sink()
    boss = make_actor(["rbac.role.grant"])
    target = make_user()
    port.set_sink(_Broken())
    try:
        with pytest.raises(RuntimeError):  # no unaudited privilege change: grant rolled back
            access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
        assert not UserRole.objects.filter(user=target, role__code="expert").exists()
        with pytest.raises(access.AccessDenied):  # the REAL authorization error survives
            access.assign_role(
                actor_id=make_user().id, target_user_id=target.id, role_code="expert"
            )
        with pytest.raises(access.ApprovalRequired):
            access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="verifier")
    finally:
        port.set_sink(old)
    assert "audit_record_failed" in caplog.text and "secret-connection-string" not in caplog.text


def test_missing_sink_is_loud_for_strict_and_quiet_for_best_effort(caplog):
    old = port.get_sink()
    port.set_sink(None)
    try:
        data = port.AuditEventData(action="a.b", outcome="success")
        port.emit_audit_event(data)  # best-effort: logged, no raise
        with pytest.raises(RuntimeError):
            port.emit_audit_event(data, strict=True)
    finally:
        port.set_sink(old)
    assert "audit_sink_missing" in caplog.text


def test_success_event_rolls_back_with_its_transaction():
    from django.db import transaction

    boss = make_actor(["rbac.role.grant"])
    target = make_user()
    before = AuditEvent.objects.count()
    with pytest.raises(ZeroDivisionError), transaction.atomic():
        access.assign_role(actor_id=boss.id, target_user_id=target.id, role_code="expert")
        1 / 0  # noqa: B018
    assert AuditEvent.objects.count() == before
    assert not UserRole.objects.filter(user=target, role__code="expert").exists()


# ------------------------------------------------------------------ identity security events
def issue(phone=PHONE):
    for key in ratelimit._client().scan_iter("otp:cool:*"):
        ratelimit._client().delete(key)
    return otp.request_otp(phone_e164=phone, purpose="login", ip="203.0.113.7")


def test_otp_failed_locked_and_rate_limited_events_without_secrets():
    issued = issue()
    real = FakeOtpDelivery.last_code(PHONE)
    wrong = f"{(int(real) + 1) % 10**6:06d}"
    with pytest.raises(otp.OtpInvalid):
        otp.verify_otp(challenge_id=issued.challenge_id, code=wrong)
    (failed,) = SecurityEvent.objects.filter(kind="otp_failed")
    assert failed.severity == "info" and failed.details == {"attempts": 1}
    for _ in range(4):
        with pytest.raises((otp.OtpInvalid, otp.OtpAttemptsExceeded)):
            otp.verify_otp(challenge_id=issued.challenge_id, code=wrong)
    assert SecurityEvent.objects.filter(kind="otp_failed").count() == 4
    (locked,) = SecurityEvent.objects.filter(kind="otp_locked")
    assert locked.details == {"attempts": 5} and locked.severity == "warning"
    with pytest.raises(otp.OtpAttemptsExceeded):  # already exhausted: no new event (no duplicates)
        otp.verify_otp(challenge_id=issued.challenge_id, code=wrong)
    assert SecurityEvent.objects.filter(kind="otp_locked").count() == 1
    with pytest.raises(ratelimit.Limited):
        otp.request_otp(phone_e164=PHONE, purpose="login", ip="203.0.113.7")
    (rl,) = SecurityEvent.objects.filter(kind="rate_limited")
    assert rl.details["scope"] == "otp_request"
    text = dump()
    assert PHONE not in text and "9121234567" not in text
    assert "code" not in json.dumps([e.details for e in SecurityEvent.objects.all()])


def test_successful_login_audits_default_role_and_no_otp_failure():
    issued = issue()
    result = otp.verify_otp(challenge_id=issued.challenge_id, code=FakeOtpDelivery.last_code(PHONE))
    assert not SecurityEvent.objects.exists()
    (e,) = events("rbac.role.grant", "success")
    assert e.target_id == result.user_id and e.metadata["via"] == "default_on_login"
    assert PHONE not in dump()


def test_refresh_reuse_is_a_critical_event_without_tokens():
    user = User.objects.create(phone_e164=PHONE)
    first = sessions.create_session(user=user, ip="203.0.113.9", user_agent="ua")
    second = sessions.rotate_refresh_token(refresh_token=first.refresh_token)
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=first.refresh_token)
    (e,) = SecurityEvent.objects.filter(kind="refresh_reuse_detected")
    assert e.severity == "critical" and e.user_id == user.id
    assert e.details["session_id"] == str(Session.objects.get().id)
    text = dump()
    for secret in (first.refresh_token, second.refresh_token, first.access_token, PHONE):
        assert secret not in text


def test_security_event_for_every_declared_kind_is_storable():
    for kind in port.SECURITY_KINDS:
        port.emit_security_event(port.SecurityEventData(kind=kind, severity="info"), strict=True)
    assert SecurityEvent.objects.count() == len(port.SECURITY_KINDS)
    json.dumps(list(SecurityEvent.objects.values_list("details", flat=True)))


@pytest.mark.parametrize(
    "hostile", ["A" * 40, "9123456789", "x" * 300, "+989121234567", "Bad Role"]
)
def test_hostile_role_code_cannot_suppress_the_denied_event(hostile):
    nobody, target = make_user(), make_user()
    with pytest.raises(access.AccessDenied):
        access.assign_role(actor_id=nobody.id, target_user_id=target.id, role_code=hostile)
    with pytest.raises(access.AccessDenied):
        access.revoke_role(actor_id=nobody.id, target_user_id=target.id, role_code=hostile)
    denied = events(outcome="denied")
    assert len(denied) == 2 and all(e.metadata["role"] == "invalid" for e in denied)
    assert hostile not in dump()


def test_user_agent_control_characters_never_break_a_strict_event():
    from apps.common import request_context

    tokens = request_context.set_client_info("203.0.113.1", "evil\x00agent\n/1.0")
    try:
        boss = make_actor(["rbac.role.grant"])
        access.assign_role(actor_id=boss.id, target_user_id=make_user().id, role_code="expert")
    finally:
        request_context.reset_client_info(tokens)
    (e,) = events("rbac.role.grant", "success")
    assert e.user_agent == "evilagent/1.0"
