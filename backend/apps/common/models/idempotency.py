import uuid

from django.db import models


class IdempotencyKey(models.Model):
    """common_idempotency_keys (docs/DATABASE.md §1)."""

    class Status:
        IN_PROGRESS = "in_progress"
        COMPLETED = "completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=128)
    # No FK yet: identity_users does not exist before Phase 02 (the FK is added there).
    user_id = models.UUIDField(null=True, blank=True)
    method = models.CharField(max_length=8)
    path = models.CharField(max_length=255)
    request_hash = models.CharField(max_length=64)
    status = models.CharField(max_length=16)
    response_status = models.PositiveSmallIntegerField(null=True, blank=True)
    response_body = models.JSONField(null=True, blank=True)
    resource_type = models.CharField(max_length=64, blank=True, default="")
    resource_id = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    # in_progress: lease deadline (crash recovery); completed: retention deadline.
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "common_idempotency_keys"
        constraints = [
            models.UniqueConstraint(
                fields=["user_id", "method", "path", "key"],
                nulls_distinct=False,  # anonymous (NULL user) requests are unique too
                name="uq_common_idem_scope_key",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["in_progress", "completed"]),
                name="ck_common_idem_status",
            ),
        ]
        indexes = [models.Index(fields=["expires_at"], name="ix_common_idem_expires")]
