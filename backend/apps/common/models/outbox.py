import uuid

from django.db import models
from django.utils import timezone


class OutboxEvent(models.Model):
    """common_outbox_events (docs/DATABASE.md §1): transactional outbox, at-least-once."""

    class Status:
        PENDING = "pending"
        PROCESSING = "processing"
        PUBLISHED = "published"
        FAILED = "failed"  # attempts exhausted; stays visible for operators

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    aggregate_type = models.CharField(max_length=64)
    aggregate_id = models.UUIDField()
    event_type = models.CharField(max_length=96)
    payload = models.JSONField()
    status = models.CharField(max_length=16, default=Status.PENDING)
    created_at = models.DateTimeField(default=timezone.now)
    available_at = models.DateTimeField(default=timezone.now)  # next attempt not before this
    locked_until = models.DateTimeField(null=True, blank=True)  # claim lease
    published_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.CharField(max_length=200, blank=True, default="")  # error type only

    class Meta:
        db_table = "common_outbox_events"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["pending", "processing", "published", "failed"]),
                name="ck_common_outbox_status",
            ),
        ]
        indexes = [
            models.Index(
                fields=["available_at"],
                condition=models.Q(status__in=["pending", "processing"]),
                name="ix_common_outbox_due",
            ),
            models.Index(fields=["created_at"], name="ix_common_outbox_created"),
        ]
