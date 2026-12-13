import uuid

from django.db import models


class BaseModel(models.Model):
    """Abstract base: UUIDv4 primary key (D-22) and UTC timestamps."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
