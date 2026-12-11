import threading
import time
import uuid
from datetime import timedelta

import pytest
from django.db import close_old_connections, connection
from django.utils import timezone

from apps.common.exceptions import ApiError
from apps.common.models import IdempotencyKey
from apps.common.services import idempotency

pytestmark = [pytest.mark.integration]

USER = uuid.uuid4()


def _run(key, handler, *, user=USER, body_hash="h1"):
    return idempotency.execute(
        key=key,
        user_id=user,
        method="POST",
        path="/api/v1/x",
        request_hash=body_hash,
        handler=handler,
    )


@pytest.mark.django_db
def test_replay_returns_stored_response_without_rerunning_handler():
    calls = []
    key = str(uuid.uuid4())

    def handler():
        calls.append(1)
        return 201, {"data": {"id": "1"}}

    first = _run(key, handler)
    second = _run(key, handler)
    assert (first.status, first.body, first.replayed) == (201, {"data": {"id": "1"}}, False)
    assert (second.status, second.body, second.replayed) == (201, {"data": {"id": "1"}}, True)
    assert len(calls) == 1


@pytest.mark.django_db
def test_same_key_different_body_is_422():
    key = str(uuid.uuid4())
    _run(key, lambda: (200, {}), body_hash="a")
    with pytest.raises(ApiError) as info:
        _run(key, lambda: (200, {}), body_hash="b")
    assert info.value.status_code == 422
    assert info.value.error_code == "idempotency_key_reuse"


@pytest.mark.django_db
def test_other_user_same_key_is_independent():
    key = str(uuid.uuid4())
    assert not _run(key, lambda: (200, {"u": 1}), user=uuid.uuid4()).replayed
    assert not _run(key, lambda: (200, {"u": 2}), user=uuid.uuid4()).replayed


@pytest.mark.django_db
def test_anonymous_scope_is_unique_too():
    key = str(uuid.uuid4())
    assert not _run(key, lambda: (200, {}), user=None).replayed
    assert _run(key, lambda: (200, {}), user=None).replayed


@pytest.mark.django_db
def test_handler_exception_releases_key_for_retry():
    key = str(uuid.uuid4())

    def boom():
        raise RuntimeError("fail")

    with pytest.raises(RuntimeError):
        _run(key, boom)
    assert not IdempotencyKey.objects.filter(key=key).exists()
    assert not _run(key, lambda: (200, {"ok": True})).replayed


@pytest.mark.django_db
def test_in_progress_within_lease_is_409_and_expired_lease_is_recoverable():
    key = str(uuid.uuid4())
    IdempotencyKey.objects.create(
        key=key,
        user_id=USER,
        method="POST",
        path="/api/v1/x",
        request_hash="h1",
        status="in_progress",
        expires_at=timezone.now() + timedelta(seconds=60),
    )
    with pytest.raises(ApiError) as info:
        _run(key, lambda: (200, {}))
    assert info.value.status_code == 409
    assert "Retry-After" in info.value.headers

    IdempotencyKey.objects.filter(key=key).update(expires_at=timezone.now() - timedelta(seconds=1))
    result = _run(key, lambda: (200, {"recovered": True}))
    assert (result.status, result.replayed) == (200, False)


@pytest.mark.django_db
def test_purge_removes_only_expired_completed_keys():
    old, fresh = str(uuid.uuid4()), str(uuid.uuid4())
    _run(old, lambda: (200, {}))
    _run(fresh, lambda: (200, {}))
    IdempotencyKey.objects.filter(key=old).update(expires_at=timezone.now() - timedelta(hours=1))
    assert idempotency.purge_expired() == 1
    assert IdempotencyKey.objects.filter(key=fresh).exists()


@pytest.mark.django_db(transaction=True)
def test_concurrent_requests_execute_handler_once():
    key = str(uuid.uuid4())
    executed = []
    outcomes = []
    barrier = threading.Barrier(8)

    def handler():
        executed.append(1)
        time.sleep(0.3)
        return 201, {"data": {"id": "42"}}

    def worker():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            result = _run(key, handler)
            outcomes.append(("ok", result.status, result.replayed))
        except ApiError as exc:
            outcomes.append(("err", exc.status_code, exc.error_code))
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(8)]
    [t.start() for t in threads]
    [t.join(timeout=30) for t in threads]

    assert len(executed) == 1  # the business effect happened exactly once
    assert len(outcomes) == 8
    for kind, status, _extra in outcomes:
        assert (kind, status) in {("ok", 201), ("err", 409)}, outcomes
    assert [o for o in outcomes if o[0] == "ok" and o[2] is False] == [("ok", 201, False)]
    # after completion a further call replays
    assert _run(key, handler).replayed


@pytest.mark.django_db
def test_completed_key_past_retention_is_reusable_even_with_a_new_body():
    key = str(uuid.uuid4())
    _run(key, lambda: (200, {"v": 1}), body_hash="a")
    IdempotencyKey.objects.filter(key=key).update(expires_at=timezone.now() - timedelta(seconds=1))
    result = _run(key, lambda: (201, {"v": 2}), body_hash="b")
    assert (result.status, result.body, result.replayed) == (201, {"v": 2}, False)
    assert IdempotencyKey.objects.filter(key=key).count() == 1


@pytest.mark.django_db(transaction=True)
def test_request_that_lost_its_lease_rolls_back_and_does_not_touch_the_new_owner():
    import threading

    from django.db import connection

    from apps.common.models import OutboxEvent

    key = str(uuid.uuid4())
    new_deadline = timezone.now() + timedelta(seconds=999)

    def take_over_from_another_connection():
        # A different thread has its own DB connection and commits independently, exactly like
        # a second request taking the expired lease over. (An update issued inside the handler's
        # own transaction would be rolled back together with it and prove nothing.)
        try:
            IdempotencyKey.objects.filter(key=key).update(expires_at=new_deadline)
        finally:
            connection.close()

    def slow_handler():
        OutboxEvent.objects.create(
            aggregate_type="t", aggregate_id=uuid.uuid4(), event_type="e", payload={}
        )  # a business effect inside the handler's transaction
        worker = threading.Thread(target=take_over_from_another_connection)
        worker.start()
        worker.join()
        return 201, {"data": "late"}

    with pytest.raises(ApiError) as info:
        _run(key, slow_handler)
    assert info.value.status_code == 409
    assert OutboxEvent.objects.count() == 0  # business effect rolled back
    row = IdempotencyKey.objects.get(key=key)  # the new owner's row is still there, untouched
    assert row.expires_at == new_deadline
    assert row.status == "in_progress"
