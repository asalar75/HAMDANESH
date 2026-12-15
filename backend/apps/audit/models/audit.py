"""audit_* tables (docs/DATABASE.md §22). Append-only; no foreign keys (history outlives users).

``audit_events`` is a RANGE-partitioned table created by raw SQL in migration 0001
(Django cannot declare partitioning), hence ``managed = False`` here.
"""

import uuid

from django.contrib.postgres.fields import ArrayField
from django.db import models

OUTCOMES = ("success", "denied", "error")
SEVERITIES = ("info", "warning", "critical")
BLOCK_KINDS = ("phone_hash", "ip", "device")


class AuditEvent(models.Model):
    pk = models.CompositePrimaryKey("id", "occurred_at")
    id = models.UUIDField(default=uuid.uuid4, editable=False)
    occurred_at = models.DateTimeField()
    actor_user_id = models.UUIDField(null=True, blank=True)
    actor_roles = ArrayField(models.CharField(max_length=48), null=True, blank=True)
    action = models.CharField(max_length=96)
    target_type = models.CharField(max_length=48, null=True, blank=True)  # noqa: DJ001
    target_id = models.UUIDField(null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, null=True, blank=True)  # noqa: DJ001
    request_id = models.UUIDField(null=True, blank=True)
    outcome = models.CharField(max_length=8)
    metadata = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "audit_events"
        managed = False


class SecurityEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    occurred_at = models.DateTimeField()
    user_id = models.UUIDField(null=True, blank=True)
    kind = models.CharField(max_length=40)
    severity = models.CharField(max_length=8)
    ip = models.GenericIPAddressField(null=True, blank=True)
    device_id = models.UUIDField(null=True, blank=True)
    details = models.JSONField(default=dict)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.UUIDField(null=True, blank=True)

    class Meta:
        db_table = "audit_security_events"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(severity__in=list(SEVERITIES)), name="ck_audit_sec_severity"
            ),
            models.CheckConstraint(
                condition=models.Q(resolved_at__isnull=True, resolved_by__isnull=True)
                | models.Q(resolved_at__isnull=False, resolved_by__isnull=False),
                name="ck_audit_sec_resolved_pair",
            ),
        ]
        indexes = [
            models.Index(fields=["severity", "-occurred_at"], name="ix_audit_sec_sev_time"),
            models.Index(fields=["user_id", "-occurred_at"], name="ix_audit_sec_user_time"),
        ]


class BlocklistEntry(models.Model):
    """Only keyed hashes are stored: never a raw phone number, IP or device id."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    kind = models.CharField(max_length=16)
    value_hash = models.CharField(max_length=64)
    reason = models.CharField(max_length=120)
    created_by = models.UUIDField(null=True, blank=True)
    created_at = models.DateTimeField()
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "audit_blocklist"
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "value_hash"], name="uq_audit_blocklist_kind_hash"
            ),
            models.CheckConstraint(
                condition=models.Q(kind__in=list(BLOCK_KINDS)), name="ck_audit_blocklist_kind"
            ),
        ]
