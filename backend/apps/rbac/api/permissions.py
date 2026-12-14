"""DRF permission factory backed by the RBAC service (fail-closed)."""

from __future__ import annotations

from rest_framework.permissions import BasePermission

from apps.rbac.services import access


def require_permission(code: str) -> type[BasePermission]:
    """``permission_classes = [require_permission("module.resource.action")]``.

    The view-level check is a first gate only; sensitive operations re-check in the service.
    """

    class _HasRbacPermission(BasePermission):
        permission_code = code

        def has_permission(self, request, view) -> bool:
            user = getattr(request, "user", None)
            if user is None or not getattr(user, "is_authenticated", False):
                return False
            return access.has_permission(getattr(user, "id", None), code)

    _HasRbacPermission.__name__ = f"RequiresPermission[{code}]"
    return _HasRbacPermission
