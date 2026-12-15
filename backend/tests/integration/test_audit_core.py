"""audit_* tables on real PostgreSQL: recording, immutability, partitions, resolution, blocklist."""

import datetime as dt
import uuid

import pytest
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from apps.audit.models import AuditEvent, BlocklistEntry, SecurityEvent
from apps.audit.services import blocklist, partitions, recorder, security
from apps.audit.services.redaction import AuditValidationError
from apps.common import request_context
from apps.rbac.services import access
from tests.rbac_helpers import grant_direct, make_actor, make_user, seed

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


@pytest.fixture(autouse=True)
def _seed():
    seed()


def ev(**kw):
    base = {"action": "rbac.role.grant", "outcome": "success"}
    base.update(kw)
    return recorder.record_event(**base)


# ------------------------------------------------------------------ recording / validation
def test_event_is_recorded_with_context():
    token = request_context.set_request_id(str(uuid.uuid4()))
    client = request_context.set_client_info("203.0.113.5", "pytest-ua/1.0")
    try:
        actor, target = uuid.uuid4(), uuid.uuid4()
        eid = ev(
            actor_user_id=actor,
            actor_roles=["client", "expert"],
            target_type="user",
            target_id=target,
            metadata={"role": "client"},
        )
    finally:
        request_context.reset_client_info(client)
        request_context.reset_request_id(token)
    row = AuditEvent.objects.get(id=eid)
    assert row.actor_user_id == actor and row.target_id == target and row.outcome == "success"
    assert row.actor_roles == ["client", "expert"] and row.metadata == {"role": "client"}
    assert row.ip == "203.0.113.5" and row.user_agent == "pytest-ua/1.0" and row.request_id


def test_non_uuid_request_id_and_bad_ip_are_stored_as_null():
    token = request_context.set_request_id("not-a-uuid")
    client = request_context.set_client_info("garbage", "x" * 400)
    try:
        eid = ev()
    finally:
        request_context.reset_client_info(client)
        request_context.reset_request_id(token)
    row = AuditEvent.objects.get(id=eid)
    assert row.request_id is None and row.ip is None and len(row.user_agent) == 255


@pytest.mark.parametrize(
    "kwargs",
    [
        {"action": "Bad Action"},
        {"action": "nodot"},
        {"action": "a." + "b" * 100},
        {"outcome": "maybe"},
        {"target_type": "Bad Type"},
        {"actor_user_id": "not-a-uuid"},
        {"actor_roles": ["Bad Role"]},
        {"metadata": {"otp": "1"}},
        {"metadata": {"note": "+989121234567"}},
        {"metadata": {"role": "person@example.com"}},
        {"metadata": {"why": "Ali Rezaei"}},
    ],
)
def test_invalid_input_is_rejected_and_nothing_is_written(kwargs):
    with pytest.raises(AuditValidationError):
        ev(**kwargs)
    assert AuditEvent.objects.count() == 0


def test_security_event_validation_and_defaults():
    sid = recorder.record_security_event(
        kind="otp_failed", severity="info", details={"attempts": 1}
    )
    row = SecurityEvent.objects.get(id=sid)
    assert row.resolved_at is None and row.details == {"attempts": 1}
    for bad in (
        {"kind": "nope", "severity": "info"},
        {"kind": "otp_failed", "severity": "low"},
        {"kind": "otp_failed", "severity": "info", "details": {"token": "x"}},
        {"kind": "otp_failed", "severity": "info", "details": {"reason": "a@b.ir"}},
        {"kind": "otp_failed", "severity": "info", "details": {"note": "short pii"}},
    ):
        with pytest.raises(AuditValidationError):
            recorder.record_security_event(**bad)
    assert SecurityEvent.objects.count() == 1


def test_failed_insert_does_not_poison_the_outer_transaction():
    with transaction.atomic():
        with pytest.raises(AuditValidationError):
            ev(action="bad")
        user = make_user()  # the surrounding transaction is still usable
        assert user.pk


# ------------------------------------------------------------------ immutability
def test_update_and_delete_of_audit_events_are_rejected_by_the_database():
    eid = ev()
    for sql in (
        "UPDATE audit_events SET action='x.y' WHERE id=%s",
        "DELETE FROM audit_events WHERE id=%s",
    ):
        with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
            cur.execute(sql, [eid])
    assert AuditEvent.objects.filter(id=eid, action="rbac.role.grant").exists()


def test_orm_save_and_delete_also_fail():
    eid = ev()
    row = AuditEvent.objects.get(id=eid)
    row.action = "x.y"
    with pytest.raises(DatabaseError), transaction.atomic():
        row.save()
    with pytest.raises(DatabaseError), transaction.atomic():
        AuditEvent.objects.filter(id=eid).delete()


def test_security_events_cannot_be_deleted_or_rewritten_only_resolved_once():
    sid = recorder.record_security_event(kind="rate_limited", severity="warning")
    with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
        cur.execute("DELETE FROM audit_security_events WHERE id=%s", [sid])
    for col, val in (("severity", "'info'"), ("kind", "'otp_failed'"), ("details", "'{\"a\":1}'")):
        with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
            cur.execute(f"UPDATE audit_security_events SET {col}={val} WHERE id=%s", [sid])  # noqa: S608
    with connection.cursor() as cur:  # the sanctioned change
        cur.execute(
            "UPDATE audit_security_events SET resolved_at=now(), resolved_by=%s WHERE id=%s",
            [uuid.uuid4(), sid],
        )
    with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "UPDATE audit_security_events SET resolved_by=%s WHERE id=%s", [uuid.uuid4(), sid]
        )


@pytest.mark.parametrize("scope", ["session", "local"])
def test_partition_move_guc_gives_no_way_to_delete_from_the_default_partition(scope):
    """M2.5-R2: no caller-settable setting may unlock DELETE (the trigger has no exception)."""
    when = dt.datetime(2031, 6, 15, 12, tzinfo=dt.UTC)
    eid = uuid.uuid4()
    AuditEvent(id=eid, occurred_at=when, action="a.b", outcome="success").save(force_insert=True)
    with connection.cursor() as cur:
        cur.execute("SELECT tableoid::regclass::text FROM audit_events WHERE id=%s", [eid])
        assert cur.fetchone()[0] == "audit_events_default"
    for stmt in (
        "SELECT set_config('audit.partition_move','on',%s)",
        "SELECT set_config('audit.partition_move','true',%s)",
    ):
        with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
            cur.execute(stmt, [scope == "local"])
            cur.execute("DELETE FROM audit_events_default WHERE id=%s", [eid])
        with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
            cur.execute(stmt, [scope == "local"])
            cur.execute("DELETE FROM audit_events WHERE id=%s", [eid])
        with pytest.raises(DatabaseError), transaction.atomic(), connection.cursor() as cur:
            cur.execute(stmt, [scope == "local"])
            cur.execute("UPDATE audit_events_default SET action='x.y' WHERE id=%s", [eid])
    assert AuditEvent.objects.filter(id=eid, action="a.b").exists()


# ------------------------------------------------------------------ partitions
def _where(eid):
    with connection.cursor() as cur:
        cur.execute("SELECT tableoid::regclass::text FROM audit_events WHERE id=%s", [eid])
        return cur.fetchone()[0]


def test_current_and_next_months_exist_and_route_rows_by_utc_month():
    partitions.ensure_partitions(3)
    now = timezone.now().astimezone(dt.UTC)
    first = now.date().replace(day=1)
    assert partitions.partition_exists(first)
    eid = ev()
    assert _where(eid) == partitions.partition_name(first)


def test_boundaries_are_utc_month_edges():
    m = dt.date(2027, 2, 1)
    partitions.ensure_partitions(0, start=m)
    last = AuditEvent(
        id=uuid.uuid4(),
        occurred_at=dt.datetime(2027, 2, 28, 23, 59, 59, tzinfo=dt.UTC),
        action="a.b",
        outcome="success",
    )
    nxt = AuditEvent(
        id=uuid.uuid4(),
        occurred_at=dt.datetime(2027, 3, 1, 0, 0, 0, tzinfo=dt.UTC),
        action="a.b",
        outcome="success",
    )
    first = AuditEvent(
        id=uuid.uuid4(),
        occurred_at=dt.datetime(2027, 2, 1, 0, 0, 0, tzinfo=dt.UTC),
        action="a.b",
        outcome="success",
    )
    for e in (last, nxt, first):
        e.save(force_insert=True)
    assert _where(last.id) == _where(first.id) == "audit_events_y2027m02"
    assert _where(nxt.id) != "audit_events_y2027m02"


def test_ensure_partitions_is_idempotent_and_validates_input():
    partitions.ensure_partitions(2, start=dt.date(2040, 1, 1))
    assert partitions.ensure_partitions(2, start=dt.date(2040, 1, 1)) == []
    for bad in (-1, 25):
        with pytest.raises(ValueError):
            partitions.ensure_partitions(bad)


def test_missing_partition_never_fails_an_insert_and_late_creation_fails_closed():
    month = dt.date(2033, 5, 1)
    assert not partitions.partition_exists(month)
    e = AuditEvent(
        id=uuid.uuid4(),
        occurred_at=dt.datetime(2033, 5, 10, tzinfo=dt.UTC),
        action="a.b",
        outcome="success",
    )
    e.save(force_insert=True)
    assert _where(e.id) == "audit_events_default"
    # Rows are NEVER moved or deleted: creating that month now is refused, the row is untouched.
    with pytest.raises(DatabaseError), transaction.atomic():
        partitions.ensure_partitions(0, start=month)
    assert _where(e.id) == "audit_events_default" and not partitions.partition_exists(month)
    assert AuditEvent.objects.filter(id=e.id).count() == 1
    # other months are unaffected by default-partition rows elsewhere
    partitions.ensure_partitions(0, start=dt.date(2033, 8, 1))
    assert partitions.partition_exists(dt.date(2033, 8, 1))


def test_maintenance_path_creates_partition_when_default_is_empty_for_that_month():
    month = dt.date(2036, 2, 1)
    assert partitions.ensure_partitions(0, start=month) == ["audit_events_y2036m02"]
    e = AuditEvent(
        id=uuid.uuid4(),
        occurred_at=dt.datetime(2036, 2, 3, tzinfo=dt.UTC),
        action="a.b",
        outcome="success",
    )
    e.save(force_insert=True)
    assert _where(e.id) == "audit_events_y2036m02"


def test_partitioning_and_indexes_exist_in_the_catalog():
    with connection.cursor() as cur:
        cur.execute(
            "SELECT partstrat FROM pg_partitioned_table WHERE partrelid='audit_events'::regclass"
        )
        assert cur.fetchone()[0] == "r"
        cur.execute("SELECT indexname FROM pg_indexes WHERE tablename='audit_events'")
        names = {r[0] for r in cur.fetchall()}
    assert {
        "audit_events_pkey",
        "ix_audit_events_actor_time",
        "ix_audit_events_target_time",
        "ix_audit_events_action_time",
    } <= names


# ------------------------------------------------------------------ resolution
def test_resolution_needs_the_service_level_permission_and_works_once():
    sid = recorder.record_security_event(kind="otp_locked", severity="warning")
    nobody = make_user()
    with pytest.raises(access.AccessDenied):
        security.resolve_security_event(event_id=sid, actor_id=nobody.id)
    boss = make_user()
    grant_direct(boss, "super_admin")  # P-24 role does NOT carry this permission
    with pytest.raises(access.AccessDenied):
        security.resolve_security_event(event_id=sid, actor_id=boss.id)
    assert SecurityEvent.objects.get(id=sid).resolved_at is None
    denied = AuditEvent.objects.filter(action="audit.security_event.resolve", outcome="denied")
    assert denied.count() == 2

    actor = make_actor(["audit.security_event.resolve"])
    row = security.resolve_security_event(event_id=sid, actor_id=actor.id)
    assert row.resolved_by == actor.id and row.resolved_at
    ok = AuditEvent.objects.get(action="audit.security_event.resolve", outcome="success")
    assert ok.target_id == sid and ok.actor_user_id == actor.id and ok.actor_roles
    with pytest.raises(security.AlreadyResolved):
        security.resolve_security_event(event_id=sid, actor_id=actor.id)
    with pytest.raises(security.SecurityEventNotFound):
        security.resolve_security_event(event_id=uuid.uuid4(), actor_id=actor.id)
    with pytest.raises(security.SecurityEventNotFound):
        security.resolve_security_event(event_id="nope", actor_id=actor.id)


def test_permission_is_defined_but_granted_to_no_role():
    from apps.rbac.models import RolePermission

    assert not RolePermission.objects.filter(
        permission__code="audit.security_event.resolve", role__is_system=True
    ).exists()


# ------------------------------------------------------------------ blocklist
def test_blocklist_stores_only_keyed_hashes_and_honours_expiry():
    entry = blocklist.add_entry(kind="phone_hash", raw_value="+989121234567", reason="fraud ring")
    assert len(entry.value_hash) == 64 and "9121234567" not in entry.value_hash
    assert blocklist.is_blocked("phone_hash", "+989121234567")
    assert not blocklist.is_blocked("phone_hash", "+989121234568")
    assert not blocklist.is_blocked("device", "+989121234567")  # kind is domain-separated
    again = blocklist.add_entry(kind="phone_hash", raw_value="+989121234567", reason="fraud ring")
    assert again.id == entry.id and BlocklistEntry.objects.count() == 1
    blocklist.add_entry(
        kind="ip",
        raw_value="2001:DB8::1",
        reason="scanner",
        expires_at=timezone.now() - dt.timedelta(seconds=1),
    )
    assert not blocklist.is_blocked("ip", "2001:db8::1")
    blocklist.add_entry(kind="ip", raw_value="203.0.113.9", reason="scanner")
    assert blocklist.is_blocked("ip", " 203.0.113.9 ")
    with connection.cursor() as cur:
        cur.execute("SELECT string_agg(row_to_json(t)::text, ' ') FROM audit_blocklist t")
        dump = cur.fetchone()[0]
    assert "203.0.113.9" not in dump and "9121234567" not in dump


@pytest.mark.parametrize(
    "kind,raw,reason",
    [
        ("nope", "x", "r"),
        ("ip", "not-an-ip", "r"),
        ("device", "", "r"),
        ("device", "d", "Bad!"),
        ("device", "x" * 200, "r"),
    ],
)
def test_blocklist_validation(kind, raw, reason):
    with pytest.raises(AuditValidationError):
        blocklist.add_entry(kind=kind, raw_value=raw, reason=reason)


def test_blocklist_db_checks():
    from django.db import IntegrityError

    with pytest.raises(IntegrityError), transaction.atomic():
        BlocklistEntry.objects.create(
            kind="bad", value_hash="a" * 64, reason="r", created_at=timezone.now()
        )


def test_concurrent_partition_creation_is_serialised():
    import threading

    from django.db import connections

    month = dt.date(2045, 7, 1)
    errors = []

    def work():
        try:
            partitions.ensure_partitions(0, start=month)
        except Exception as exc:
            errors.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=work) for _ in range(4)]
    [t.start() for t in threads]
    [t.join(20) for t in threads]
    assert not errors and partitions.partition_exists(month)
