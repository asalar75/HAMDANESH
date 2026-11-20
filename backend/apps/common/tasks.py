"""Celery tasks (P-04). Sample/infrastructure only; no domain events exist in Phase 01."""

from celery import shared_task

from apps.common.services import idempotency, outbox


@shared_task(name="common.process_outbox")
def process_outbox() -> dict[str, int]:
    return outbox.publish_pending()


@shared_task(name="common.purge_idempotency_keys")
def purge_idempotency_keys() -> int:
    return idempotency.purge_expired()
