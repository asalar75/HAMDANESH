"""Test-only URLs: real identity routes + RBAC-gated probe views (never used in production)."""

from django.urls import include, path
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.api.authentication import BearerJWTAuthentication
from apps.rbac.api.permissions import require_permission
from apps.rbac.services import access


class GatedRead(APIView):
    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [require_permission("rbac.role.read")]

    def get(self, request):
        return Response({"data": {"ok": True}})


class UngatedAssign(APIView):
    """Only IsAuthenticated at the view layer: the SERVICE layer must still refuse."""

    authentication_classes = [BearerJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            access.assign_role(
                actor_id=request.user.id,
                target_user_id=request.data.get("target"),
                role_code=request.data.get("role"),
            )
        except access.RbacError as exc:  # e.g. approval_required: still a denial for the caller
            raise PermissionDenied() from exc
        return Response({"data": {"granted": True}})


class UnauthGated(APIView):
    """No authentication class: request.user is anonymous -> must be denied (fail-closed)."""

    authentication_classes: list = []
    permission_classes = [require_permission("rbac.role.read")]

    def get(self, request):
        return Response({"data": {"ok": True}})


urlpatterns = [
    path("api/v1/", include("apps.common.api.urls")),
    path("api/v1/", include("apps.identity.api.urls")),
    path("api/v1/test/rbac/read", GatedRead.as_view()),
    path("api/v1/test/rbac/assign", UngatedAssign.as_view()),
    path("api/v1/test/rbac/anon", UnauthGated.as_view()),
]
handler404 = "apps.common.api.errors.handler404"
handler500 = "apps.common.api.errors.handler500"
