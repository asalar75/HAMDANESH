"""rbac_* tables (docs/DATABASE.md §3). Roles/permissions are data; user links are append-only."""

import uuid

from django.db import models
from django.db.models.functions import Coalesce

_SCOPES = ("platform", "organization")
_NIL_UUID = uuid.UUID(int=0)


class Role(models.Model):
    class Scope:
        PLATFORM = "platform"
        ORGANIZATION = "organization"
        ALL = _SCOPES

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=48, unique=True)
    name = models.CharField(max_length=120)
    scope = models.CharField(max_length=16)
    is_system = models.BooleanField(default=True)  # system roles are never deleted
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "rbac_roles"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(scope__in=list(_SCOPES)), name="ck_rbac_role_scope"
            ),
        ]

    def __repr__(self) -> str:
        return f"<Role {self.code}>"


class Permission(models.Model):
    """Code format ``<module>.<resource>.<action>``; no wildcards (validated in the catalog)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=96, unique=True)
    description = models.CharField(max_length=255, null=True, blank=True)  # noqa: DJ001  (NULL per DATABASE.md)

    class Meta:
        db_table = "rbac_permissions"

    def __repr__(self) -> str:
        return f"<Permission {self.code}>"


class RolePermission(models.Model):
    pk = models.CompositePrimaryKey("role", "permission")
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="role_permissions")
    permission = models.ForeignKey(
        Permission, on_delete=models.PROTECT, related_name="role_permissions"
    )

    class Meta:
        db_table = "rbac_role_permissions"


class UserRole(models.Model):
    """A grant is never deleted: revocation sets ``revoked_at`` (history is kept).

    ``organization_id`` has NO foreign key yet: ``organizations_organizations`` does not exist
    (organizations are out of MVP scope) and creating it is forbidden in M2.4.
    ``granted_by`` NULL means a system grant (explicit, logged; see services.access).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        "identity.User", on_delete=models.PROTECT, related_name="role_grants", db_index=False
    )  # covered by ix_rbac_user_roles_user
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="user_grants")
    organization_id = models.UUIDField(null=True, blank=True)
    granted_by = models.ForeignKey(
        "identity.User", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    granted_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "rbac_user_roles"
        constraints = [
            models.UniqueConstraint(
                "user",
                "role",
                Coalesce(
                    "organization_id", models.Value(_NIL_UUID, output_field=models.UUIDField())
                ),
                condition=models.Q(revoked_at__isnull=True),
                name="uq_rbac_user_role_active",
            ),
            models.CheckConstraint(
                condition=models.Q(revoked_at__isnull=True)
                | models.Q(revoked_at__gte=models.F("granted_at")),
                name="ck_rbac_user_role_revoke_order",
            ),
        ]
        indexes = [models.Index(fields=["user"], name="ix_rbac_user_roles_user")]
