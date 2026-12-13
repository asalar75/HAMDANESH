import uuid

from django.db import models

_PURPOSES = ("login", "change_phone", "sensitive_action")


class OtpChallenge(models.Model):
    """identity_otp_challenges (docs/DATABASE.md §2). Only the HMAC of the code is stored."""

    class Purpose:
        LOGIN = "login"
        CHANGE_PHONE = "change_phone"
        SENSITIVE_ACTION = "sensitive_action"
        ALL = _PURPOSES

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_e164 = models.CharField(max_length=16)
    purpose = models.CharField(max_length=16)
    code_hash = models.CharField(max_length=64)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    request_ip = models.GenericIPAddressField(null=True, blank=True)
    device_fingerprint_hash = models.CharField(max_length=64, null=True, blank=True)  # noqa: DJ001  (NULL per DATABASE.md)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "identity_otp_challenges"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(purpose__in=list(_PURPOSES)), name="ck_identity_otp_purpose"
            ),
            # DB-level guarantee that the attempt cap can never be exceeded, even by a bug.
            models.CheckConstraint(
                condition=models.Q(attempts__lte=models.F("max_attempts")),
                name="ck_identity_otp_attempts_cap",
            ),
        ]
        indexes = [
            models.Index(
                fields=["phone_e164", "-created_at"], name="ix_identity_otp_phone_created"
            ),
            models.Index(fields=["expires_at"], name="ix_identity_otp_expires"),
        ]

    def __repr__(self) -> str:
        return f"<OtpChallenge {self.id}>"
