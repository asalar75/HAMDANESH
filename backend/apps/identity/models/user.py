from django.db import models

from apps.common.models import BaseModel

_STATUSES = ("active", "suspended", "banned", "deactivated")


class User(BaseModel):
    """identity_users (docs/DATABASE.md §2). Not a django.contrib.auth user.

    ``avatar_file_id`` has no FK yet: documents_files arrives in Phase 03.
    """

    class Status:
        ACTIVE = "active"
        SUSPENDED = "suspended"
        BANNED = "banned"
        DEACTIVATED = "deactivated"
        ALL = _STATUSES

    phone_e164 = models.CharField(max_length=16, unique=True)
    phone_verified_at = models.DateTimeField(null=True, blank=True)
    display_name = models.CharField(max_length=120, null=True, blank=True)  # noqa: DJ001  (NULL per DATABASE.md)
    first_name = models.CharField(max_length=80, null=True, blank=True)  # noqa: DJ001  (NULL per DATABASE.md)
    last_name = models.CharField(max_length=80, null=True, blank=True)  # noqa: DJ001  (NULL per DATABASE.md)
    avatar_file_id = models.UUIDField(null=True, blank=True)
    bio = models.TextField(null=True, blank=True)  # noqa: DJ001  (NULL per DATABASE.md)
    locale = models.CharField(max_length=10, default="fa")
    timezone = models.CharField(max_length=64, default="Asia/Tehran")
    country_code = models.CharField(max_length=2, default="IR")
    status = models.CharField(max_length=16, default=Status.ACTIVE)
    is_staff = models.BooleanField(default=False)
    last_login_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "identity_users"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=list(_STATUSES)), name="ck_identity_user_status"
            ),
        ]
        indexes = [
            models.Index(fields=["status"], name="ix_identity_user_status"),
            models.Index(fields=["created_at"], name="ix_identity_user_created"),
        ]

    # DRF's IsAuthenticated looks at these (django.contrib.auth is not installed).
    is_authenticated = True
    is_anonymous = False

    def __repr__(self) -> str:  # never expose the phone number in logs/tracebacks
        return f"<User {self.id}>"
