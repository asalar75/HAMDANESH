import threading
import uuid
from datetime import timedelta

import pytest
from django.db import close_old_connections, connection, transaction
from django.test import override_settings
from django.utils import timezone

from apps.common.models import OutboxEvent
from apps.common.services import outbox

pytestmark = [pytest.mark.integration]


def _record(event_type="test.event", payload=None):
    return outbox.record_event(
        aggregate_type="test",
        aggregate_id=uuid.uuid4(),
        event_type=event_type,
        payload=payload or {"n": 1},
    )


@pytest.mark.django_db(transaction=True)
def test_event_is_saved_only_if_business_transaction_commits():
    with pytest.raises(RuntimeError), transaction.atomic():
        _record()
        raise RuntimeError("business failure")
    assert OutboxEvent.objects.count() == 0

    with transaction.atomic():
        _record()
    assert OutboxEvent.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_record_outside_transaction_is_rejected():
    with pytest.raises(RuntimeError):
        _record()


@pytest.mark.django_db
def test_publish_success_marks_published():
    seen = []
    outbox.register_handler("test.event", lambda e: seen.append(e.payload))
    _record(payload={"a": 1})
    assert outbox.publish_pending() == {"published": 1, "retried": 0, "failed": 0, "lost": 0}
    event = OutboxEvent.objects.get()
    assert (event.status, event.attempts, seen) == ("published", 1, [{"a": 1}])
    assert event.published_at is not None
    assert outbox.publish_pending()["published"] == 0  # nothing is delivered twice


@pytest.mark.django_db
@override_settings(OUTBOX_MAX_ATTEMPTS=3, OUTBOX_BACKOFF_BASE_SECONDS=10)
def test_failure_retries_with_backoff_then_fails():
    def broken(_event):
        raise ValueError("secret-detail")

    outbox.register_handler("test.event", broken)
    _record()
    assert outbox.publish_pending()["retried"] == 1
    event = OutboxEvent.objects.get()
    assert (event.status, event.attempts, event.last_error) == ("pending", 1, "ValueError")
    assert event.available_at > timezone.now()  # backoff: not due yet
    assert outbox.publish_pending() == {"published": 0, "retried": 0, "failed": 0, "lost": 0}

    for _ in range(2):  # make it due again twice -> attempts 2, 3
        OutboxEvent.objects.update(available_at=timezone.now() - timedelta(seconds=1))
        outbox.publish_pending()
    event = OutboxEvent.objects.get()
    assert (event.status, event.attempts) == ("failed", 3)
    assert "secret-detail" not in event.last_error


@pytest.mark.django_db
def test_event_without_handler_is_retried_not_lost():
    _record(event_type="nobody.listens")
    assert outbox.publish_pending()["retried"] == 1
    assert OutboxEvent.objects.get().last_error == "no_handler"


@pytest.mark.django_db
def test_stuck_processing_row_is_reclaimed_after_lease():
    outbox.register_handler("test.event", lambda e: None)
    event = _record()
    OutboxEvent.objects.filter(pk=event.pk).update(
        status="processing", locked_until=timezone.now() - timedelta(seconds=1)
    )
    assert outbox.publish_pending()["published"] == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_workers_never_process_same_event_twice():
    processed = []
    lock = threading.Lock()

    def handler(event):
        with lock:
            processed.append(event.pk)

    outbox.register_handler("test.event", handler)
    with transaction.atomic():
        for _ in range(40):
            _record()
    barrier = threading.Barrier(4)

    def worker():
        close_old_connections()
        try:
            barrier.wait(timeout=10)
            while outbox.publish_pending(batch_size=5)["published"]:
                pass
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(4)]
    [t.start() for t in threads]
    [t.join(timeout=60) for t in threads]
    assert len(processed) == 40
    assert len(set(processed)) == 40  # no duplicates
    assert OutboxEvent.objects.filter(status="published").count() == 40


@pytest.mark.django_db
def test_handler_keyerror_is_a_failure_not_misreported_as_missing_handler():
    def buggy(_event):
        raise KeyError("x")

    outbox.register_handler("test.event", buggy)
    _record()
    outbox.publish_pending()
    assert OutboxEvent.objects.get().last_error == "KeyError"


@pytest.mark.django_db
def test_slow_worker_that_lost_its_lease_cannot_overwrite_the_new_owner():
    """A takes the event, its lease expires, B reclaims it; A's late result must be ignored."""

    def slow_then_reclaimed(event):
        # Simulate another worker reclaiming the event while this handler is still running.
        OutboxEvent.objects.filter(pk=event.pk).update(
            locked_until=timezone.now() + timedelta(seconds=999), attempts=99
        )

    outbox.register_handler("test.event", slow_then_reclaimed)
    _record()
    counters = outbox.publish_pending()
    assert counters["lost"] == 1 and counters["published"] == 0
    event = OutboxEvent.objects.get()
    assert (event.status, event.attempts) == ("processing", 99)  # untouched by the stale worker
