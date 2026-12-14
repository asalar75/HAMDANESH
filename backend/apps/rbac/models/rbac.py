"""rbac_* tables (docs/DATABASE.md §3). Roles/permissions are data; user links are append-only."""

import uuid

from django.db import models
from django.db.models.functions import Coalesce

_SCOPES = ("platform", "organization")
_NIL_UUID = uuid.UUID(int=0)
_ACTIONS = ("grant", "revoke")
_CHANGE_STATUSES = ("pending", "executed", "expired")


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


class RoleChangeRequest(models.Model):
    """Two-person control for PRIVILEGED roles (P-24): requester, approver and target are distinct.

    The approver is never taken from caller-supplied input: ``approved_by`` is the authenticated
    caller of ``approve_privileged_change``. Rows are kept (history); no endpoint exists yet.
    """

    class Action:
        GRANT = "grant"
        REVOKE = "revoke"
        ALL = _ACTIONS

    class Status:
        PENDING = "pending"
        EXECUTED = "executed"
        EXPIRED = "expired"  # historical: a pending request whose TTL passed (frees the UQ)
        ALL = _CHANGE_STATUSES

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    action = models.CharField(max_length=8)
    target_user = models.ForeignKey(
        "identity.User", on_delete=models.PROTECT, related_name="role_change_targets"
    )
    role = models.ForeignKey(Role, on_delete=models.PROTECT, related_name="+")
    requested_by = models.ForeignKey(
        "identity.User", on_delete=models.PROTECT, related_name="role_change_requests"
    )
    approved_by = models.ForeignKey(
        "identity.User", on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    status = models.CharField(max_length=8, default=Status.PENDING)  # pending|executed|expired
    requested_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "rbac_role_change_requests"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(action__in=list(_ACTIONS)), name="ck_rbac_change_action"
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=list(_CHANGE_STATUSES)), name="ck_rbac_change_status"
            ),
            # requester != target; approver != requester and != target (DB-level backstop).
            models.CheckConstraint(
                condition=~models.Q(requested_by=models.F("target_user")),
                name="ck_rbac_change_requester_not_target",
            ),
            models.CheckConstraint(
                condition=models.Q(approved_by__isnull=True)
                | (
                    ~models.Q(approved_by=models.F("requested_by"))
                    & ~models.Q(approved_by=models.F("target_user"))
                ),
                name="ck_rbac_change_approver_distinct",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["pending", "expired"], approved_by__isnull=True)
                | models.Q(status="executed", approved_by__isnull=False),
                name="ck_rbac_change_status_approver",
            ),
            models.UniqueConstraint(
                "target_user",
                "role",
                "action",
                condition=models.Q(status="pending"),
                name="uq_rbac_change_pending",
            ),
        ]
        indexes = [models.Index(fields=["status", "expires_at"], name="ix_rbac_change_status")]
