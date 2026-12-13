from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import health
from .errors import ApiError
from .serializers import ErrorResponseSerializer, HealthResponseSerializer


class LiveView(APIView):
    """Process liveness; does not touch dependencies."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    @extend_schema(
        operation_id="health_live",
        summary="Liveness",
        responses={200: HealthResponseSerializer},
        tags=["health"],
    )
    def get(self, request):
        return Response({"data": {"status": "ok"}})


class ReadyView(APIView):
    """Readiness: real PostgreSQL and Redis checks; 503 if any is down (no internals leaked)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    @extend_schema(
        operation_id="health_ready",
        summary="Readiness",
        responses={200: HealthResponseSerializer, 503: ErrorResponseSerializer},
        tags=["health"],
    )
    def get(self, request):
        results = health.run_checks()
        failed = [name for name, ok in results.items() if not ok]
        if failed:
            raise ApiError(
                "service_unavailable",
                "سرویس آمادهٔ پاسخ‌گویی نیست.",
                status_code=503,
                details=[
                    {"field": name, "code": "unavailable", "message": "در دسترس نیست."}
                    for name in failed
                ],
            )
        return Response({"data": {"status": "ready"}})
