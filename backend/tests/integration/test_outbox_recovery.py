"""Outbox recovery with REAL worker processes, PostgreSQL and Redis (no mocks, no sleeps).

Workers are separate OS processes. Synchronisation uses a stdout/stdin barrier: the worker prints
``CLAIMED`` once it holds the lease and blocks until the test releases or SIGKILLs it. Lease expiry
is made deterministic by moving ``locked_until`` into the past instead of waiting for wall time.
"""

import json
import os
import select
import signal
import subprocess
import sys
import uuid
from datetime import timedelta
from pathlib import Path
from urllib.parse import quote

import pytest
from django.db import connection
from django.test import override_settings
from django.utils import timezone

from apps.common.fingerprint import backoff_seconds
from apps.common.models import OutboxEvent
from apps.common.services import outbox

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]

BACKEND_ROOT = Path(__file__).resolve().parents[2]
WORKER = Path(__file__).with_name("outbox_worker_process.py")
TIMEOUT = 60  # upper bound for a barrier; a healthy run takes well under a second


def _test_database_url() -> str:
    s = connection.settings_dict
    auth = f"{quote(s['USER'], safe='')}:{quote(s['PASSWORD'], safe='')}"
    return f"postgres://{auth}@{s['HOST']}:{s['PORT']}/{s['NAME']}"


def _start_worker() -> subprocess.Popen:
    env = {**os.environ, "DATABASE_URL": _test_database_url(), "PYTHONPATH": str(BACKEND_ROOT)}
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.test"
    return subprocess.Popen(  # noqa: S603
        [sys.executable, str(WORKER)],
        cwd=BACKEND_ROOT,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )


def _read_line(proc: subprocess.Popen) -> str:
    stdout = proc.stdout
    assert stdout is not None
    ready, _, _ = select.select([stdout], [], [], TIMEOUT)
    assert ready, "worker did not respond within the barrier timeout"
    line = stdout.readline()
    assert line, "worker exited before reaching the barrier"
    return line.strip()


def _wait_claimed(proc: subprocess.Popen) -> None:
    assert _read_line(proc) == "CLAIMED"


def _record_event() -> OutboxEvent:
    from django.db import transaction

    with transaction.atomic():
        return outbox.record_event(
            aggregate_type="test",
            aggregate_id=uuid.uuid4(),
            event_type="recovery.test",
            payload={"n": 1},
        )


def _expire_lease(event_id) -> None:
    OutboxEvent.objects.filter(pk=event_id).update(
        locked_until=timezone.now() - timedelta(seconds=1)
    )


@pytest.fixture
def workers():
    started: list[subprocess.Popen] = []
    yield started
    for proc in started:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=TIMEOUT)
        for stream in (proc.stdin, proc.stdout):
            if stream:
                stream.close()


def test_killed_worker_event_is_reclaimed_after_lease_and_runs_once(workers):
    event = _record_event()
    worker = _start_worker()
    workers.append(worker)
    _wait_claimed(worker)

    row = OutboxEvent.objects.get(pk=event.pk)
    assert (row.status, row.attempts) == ("processing", 1)
    assert row.locked_until > timezone.now()

    # While the lease is valid no other worker may take the event.
    effects: list[uuid.UUID] = []
    outbox.register_handler("recovery.test", lambda e: effects.append(e.pk))
    assert outbox.publish_pending() == {"published": 0, "retried": 0, "failed": 0, "lost": 0}
    assert effects == []

    worker.send_signal(signal.SIGKILL)  # the worker dies mid-processing
    worker.wait(timeout=TIMEOUT)
    assert OutboxEvent.objects.get(pk=event.pk).status == "processing"  # nothing cleaned up

    # Lease still valid right after the crash: not reclaimable yet.
    assert outbox.publish_pending()["published"] == 0
    _expire_lease(event.pk)

    assert outbox.publish_pending() == {"published": 1, "retried": 0, "failed": 0, "lost": 0}
    row = OutboxEvent.objects.get(pk=event.pk)
    assert (row.status, row.attempts, row.last_error) == ("published", 2, "")
    assert row.published_at is not None and row.locked_until is None
    assert effects == [
        event.pk
    ]  # the external effect ran exactly once (the dead worker never got there)
    assert outbox.publish_pending()["published"] == 0  # and is never delivered again


@override_settings(OUTBOX_MAX_ATTEMPTS=5, OUTBOX_BACKOFF_BASE_SECONDS=10)
def test_reclaimed_event_that_then_fails_follows_retry_and_backoff_contract(workers):
    event = _record_event()
    worker = _start_worker()
    workers.append(worker)
    _wait_claimed(worker)
    worker.send_signal(signal.SIGKILL)
    worker.wait(timeout=TIMEOUT)
    _expire_lease(event.pk)

    def broken(_event):
        raise ValueError("boom")

    outbox.register_handler("recovery.test", broken)
    before = timezone.now()
    assert outbox.publish_pending() == {"published": 0, "retried": 1, "failed": 0, "lost": 0}
    row = OutboxEvent.objects.get(pk=event.pk)
    assert (row.status, row.attempts, row.last_error) == ("pending", 2, "ValueError")
    assert row.locked_until is None
    # attempts counts the crashed claim too, so the backoff is the one for attempt 2.
    assert row.available_at >= before + timedelta(seconds=backoff_seconds(2, 10))
    assert outbox.publish_pending() == {"published": 0, "retried": 0, "failed": 0, "lost": 0}


def test_stale_worker_resuming_after_reclaim_cannot_overwrite_the_new_owner(workers):
    event = _record_event()
    stale = _start_worker()
    workers.append(stale)
    _wait_claimed(stale)  # the stale worker holds the lease and is "stuck" inside its handler
    _expire_lease(event.pk)  # its lease runs out while it is still alive

    effects: list[uuid.UUID] = []
    outbox.register_handler("recovery.test", lambda e: effects.append(e.pk))
    assert outbox.publish_pending()["published"] == 1  # a second worker reclaims and finishes
    after_new_owner = OutboxEvent.objects.get(pk=event.pk)
    assert (after_new_owner.status, after_new_owner.attempts) == ("published", 2)

    assert stale.stdin is not None
    stale.stdin.write("release\n")  # the stale worker wakes up and tries to report success
    stale.stdin.flush()
    assert json.loads(_read_line(stale)) == {"published": 0, "retried": 0, "failed": 0, "lost": 1}
    stale.wait(timeout=TIMEOUT)

    final = OutboxEvent.objects.get(pk=event.pk)
    assert (final.status, final.attempts, final.last_error) == ("published", 2, "")
    assert final.published_at == after_new_owner.published_at  # not overwritten
    # At-least-once is the documented contract: both handlers ran, so consumers must be idempotent.
    assert effects == [event.pk]
