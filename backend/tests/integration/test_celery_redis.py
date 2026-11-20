"""Real Redis broker round-trip with an in-process Celery worker (needs REDIS_URL + PostgreSQL)."""

import time
import uuid

import pytest
from django.db import transaction

from apps.common.models import OutboxEvent
from apps.common.services import outbox
from apps.common.tasks import process_outbox

pytestmark = [pytest.mark.integration]


@pytest.mark.django_db(transaction=True)
def test_task_runs_via_real_redis_broker():
    from celery.contrib.testing.worker import start_worker

    from config.celery import app

    outbox.register_handler("test.event", lambda e: None)
    with transaction.atomic():
        outbox.record_event(
            aggregate_type="t", aggregate_id=uuid.uuid4(), event_type="test.event", payload={}
        )
    with start_worker(app, perform_ping_check=False, loglevel="WARNING"):
        result = process_outbox.delay()
        assert result.get(timeout=20)["published"] == 1
    deadline = time.time() + 5
    while time.time() < deadline and OutboxEvent.objects.filter(status="published").count() < 1:
        time.sleep(0.1)
    assert OutboxEvent.objects.get().status == "published"
