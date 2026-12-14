import uuid

from django.db import models

from .user import User


class Session(models.Model):
    """identity_sessions (docs/DATABASE.md §2; P-06).

    ``refresh_token_hash`` is the SHA-256 of the CURRENT opaque refresh token (never the token).
    ``previous_refresh_hash`` keeps the documented "last consumed" hash; the complete list of
    consumed hashes lives in RefreshTokenHistory so replay of ANY older token is detected.
    ``device_id`` has no FK: identity_devices is not part of M2.3.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)  # claim ``sid``
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="sessions")
    refresh_token_hash = models.CharField(max_length=64, unique=True)
    previous_refresh_hash = models.CharField(max_length=64, null=True, blank=True)  # noqa: DJ001
    device_id = models.UUIDField(null=True, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, null=True, blank=True)  # noqa: DJ001
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField()
    expires_at = models.DateTimeField()  # absolute lifetime; rotation does not extend it
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoke_reason = models.CharField(max_length=32, null=True, blank=True)  # noqa: DJ001

    class Meta:
        db_table = "identity_sessions"
        indexes = [
            models.Index(
                fields=["user"],
                name="ix_identity_sess_user_active",
                condition=models.Q(revoked_at__isnull=True),
            ),
            models.Index(fields=["expires_at"], name="ix_identity_session_expires"),
        ]

    def __repr__(self) -> str:
        return f"<Session {self.id}>"


class RefreshTokenHistory(models.Model):
    """identity_refresh_token_history — added by M2.3 (not in the original schema).

    One row per CONSUMED refresh token hash of a session. A presented token that is not the
    session's current one but is found here is a replay (P-06): the session is revoked.
    ``previous_refresh_hash`` alone only remembers one generation back, so a token two or more
    rotations old would look like an unknown (harmless) token.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="used_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    consumed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "identity_refresh_token_history"
        indexes = [models.Index(fields=["session"], name="ix_identity_rth_session")]

    def __repr__(self) -> str:
        return f"<RefreshTokenHistory {self.id}>"
