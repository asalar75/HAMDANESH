"""Test-only URL configuration (never imported by production settings)."""

from django.urls import include, path
from rest_framework import serializers
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.idempotent import idempotent
from apps.common.api.serializers import TomanField
from apps.common.models import OutboxEvent

CALLS: list[int] = []


class PaymentInput(serializers.Serializer):
    price_toman = TomanField()


class EchoView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    @idempotent(required=True)
    def post(self, request):
        serializer = PaymentInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        CALLS.append(1)
        return Response({"data": {"price_toman": serializer.validated_data["price_toman"]}}, 201)


class DefaultDeniedView(APIView):
    """No permission_classes declared -> secure default (DenyAll) must apply."""

    def get(self, request):
        return Response({"data": "should-not-be-reachable"})


class EventSerializer(serializers.Serializer):
    id = serializers.UUIDField()


class EventList(ListAPIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []
    serializer_class = EventSerializer
    queryset = OutboxEvent.objects.all()


class BoomView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []

    def get(self, request):
        raise RuntimeError("secret internal detail")


urlpatterns = [
    path("api/v1/", include("apps.common.api.urls")),
    path("api/v1/test/echo", EchoView.as_view()),
    path("api/v1/test/denied", DefaultDeniedView.as_view()),
    path("api/v1/test/events", EventList.as_view()),
    path("api/v1/test/boom", BoomView.as_view()),
]
handler404 = "apps.common.api.errors.handler404"
handler500 = "apps.common.api.errors.handler500"
