from rest_framework.permissions import BasePermission


class DenyAll(BasePermission):
    """Default permission: every view must opt in explicitly (secure by default)."""

    def has_permission(self, request, view) -> bool:
        return False
