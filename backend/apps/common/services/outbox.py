"""Transactional outbox (at-least-once delivery; consumers MUST be idempotent).

* ``record_event`` must be called inside the business transaction, so the event exists iff the
  business change committed;
* ``publish_pending`` claims due rows with ``SELECT ... FOR UPDATE SKIP LOCKED`` and a lease, so
  concurrent workers never process the same row at once and crashed workers' rows are reclaimed;
* failures retry with exponential backoff up to ``OUTBOX_MAX_ATTEMPTS``, then ``failed``;
* the cap also covers worker crashes (P-18): an event whose lease expired after the last allowed
  attempt is moved to ``failed`` by the next claim, atomically and never delivered again, with
  ``attempts`` and the previous error kept for operators (nothing is silently dropped).
"""

import logging
import uuid
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from apps.common.fingerprint import backoff_seconds
from apps.common.models import OutboxEvent

logger = logging.getLogger(__name__)


class NoHandlerError(Exception):
    """No handler is registered for the event type (retried, never silently dropped)."""


Handler = Callable[[OutboxEvent], None]
_HANDLERS: dict[str, list[Handler]] = {}


def register_handler(event_type: str, handler: Handler) -> None:
    _HANDLERS.setdefault(event_type, []).append(handler)


def clear_handlers() -> None:  # for tests
    _HANDLERS.clear()


def record_event(
    *, aggregate_type: str, aggregate_id: uuid.UUID, event_type: str, payload: dict[str, Any]
) -> OutboxEvent:
    if not connection.in_atomic_block:
        raise RuntimeError("record_event() must run inside the business transaction.")
    return OutboxEvent.objects.create(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload=payload,
    )


def _backoff(attempts: int) -> timedelta:
    return timedelta(seconds=backoff_seconds(attempts, settings.OUTBOX_BACKOFF_BASE_SECONDS))


CRASH_CAP_MARKER = "lease_expired_max_attempts"


def _exhausted_error(previous: str) -> str:
    """Keep the previous error (if any) and record why the event was failed (<= 200 chars)."""
    return f"{previous[:150]}; {CRASH_CAP_MARKER}" if previous else CRASH_CAP_MARKER


def _claim(batch_size: int) -> tuple[list[OutboxEvent], int]:
    """Claim due events. Returns (claimed events, number moved to ``failed`` by the attempt cap)."""
    now = timezone.now()
    claimed: list[OutboxEvent] = []
    exhausted = 0
    with transaction.atomic():
        due = list(
            OutboxEvent.objects.select_for_update(skip_locked=True)
            .filter(available_at__lte=now)
            .filter(
                Q(status=OutboxEvent.Status.PENDING)
                | Q(status=OutboxEvent.Status.PROCESSING, locked_until__lt=now)
            )
            .order_by("created_at")[:batch_size]
        )
        for event in due:
            if event.attempts >= settings.OUTBOX_MAX_ATTEMPTS:
                # Reclaimed after the last allowed attempt never finished (worker crash/lease
                # loss): poison message. The row is locked (FOR UPDATE), so this transition is
                # atomic and a stale worker's final write no longer matches ``processing``.
                event.status = OutboxEvent.Status.FAILED
                event.locked_until = None
                event.last_error = _exhausted_error(event.last_error)
                event.save(update_fields=["status", "locked_until", "last_error"])
                exhausted += 1
                logger.error(
                    "outbox event %s moved to failed: %s attempts used, lease expired",
                    event.pk,
                    event.attempts,
                )
                continue
            event.status = OutboxEvent.Status.PROCESSING
            event.attempts += 1
            event.locked_until = now + timedelta(seconds=settings.OUTBOX_LEASE_SECONDS)
            event.save(update_fields=["status", "attempts", "locked_until"])
            claimed.append(event)
    return claimed, exhausted


def _dispatch(event: OutboxEvent) -> None:
    handlers = _HANDLERS.get(event.event_type)
    if not handlers:
        raise NoHandlerError(event.event_type)
    for handler in handlers:
        handler(event)


def _owned(event: OutboxEvent):
    """Rows still held by THIS claim: guards against writes after a lease takeover."""
    return OutboxEvent.objects.filter(
        pk=event.pk, status=OutboxEvent.Status.PROCESSING, locked_until=event.locked_until
    )


def publish_pending(batch_size: int | None = None) -> dict[str, int]:
    """Process one batch. Returns counters (published, retried, failed, lost)."""
    counters = {"published": 0, "retried": 0, "failed": 0, "lost": 0}
    events, exhausted = _claim(batch_size or settings.OUTBOX_BATCH_SIZE)
    counters["failed"] += exhausted
    for event in events:
        try:
            _dispatch(event)
        except Exception as exc:  # any handler error must be retried/recorded
            error = "no_handler" if isinstance(exc, NoHandlerError) else type(exc).__name__
            exhausted = event.attempts >= settings.OUTBOX_MAX_ATTEMPTS
            changed = _owned(event).update(
                status=OutboxEvent.Status.FAILED if exhausted else OutboxEvent.Status.PENDING,
                available_at=timezone.now() + _backoff(event.attempts),
                locked_until=None,
                last_error=error,
            )
            if changed:
                counters["failed" if exhausted else "retried"] += 1
            else:
                counters["lost"] += 1
            logger.warning(
                "outbox event %s failed (%s), attempt %s", event.pk, error, event.attempts
            )
        else:
            changed = _owned(event).update(
                status=OutboxEvent.Status.PUBLISHED,
                published_at=timezone.now(),
                locked_until=None,
                last_error="",
            )
            counters["published" if changed else "lost"] += 1
    return counters
