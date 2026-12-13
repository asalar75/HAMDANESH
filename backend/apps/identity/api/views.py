from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.serializers import ErrorResponseSerializer
from apps.common.exceptions import ApiError
from apps.identity.services import otp, ratelimit
from apps.identity.services.delivery import OtpDeliveryUnavailable

from .serializers import OtpRequestResponseSerializer, OtpRequestSerializer


class OtpRequestView(APIView):
    """POST /api/v1/auth/otp/request — the response never reveals whether the phone has an account.

    ``POST /auth/otp/verify`` is intentionally not exposed yet: it returns tokens (P-06, M2.3).
    """

    permission_classes = [AllowAny]  # public by design (login entry point)
    authentication_classes: list = []
    throttle_classes: list = []  # limits are enforced in the service (Redis, fail-closed)

    @extend_schema(
        operation_id="auth_otp_request",
        summary="درخواست کد یک‌بارمصرف (OTP)",
        request=OtpRequestSerializer,
        responses={
            202: OtpRequestResponseSerializer,
            400: ErrorResponseSerializer,
            429: ErrorResponseSerializer,
            503: ErrorResponseSerializer,
        },
        tags=["auth"],
    )
    def post(self, request):
        serializer = OtpRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            issued = otp.request_otp(
                phone_e164=serializer.validated_data["phone"],
                purpose=serializer.validated_data["purpose"],
                ip=request.META.get("REMOTE_ADDR"),
                device_fingerprint=request.headers.get("X-Device-Fingerprint"),
            )
        except ratelimit.Limited as exc:
            raise ApiError(
                "rate_limited",
                "تعداد درخواست‌ها بیش از حد مجاز است؛ بعداً دوباره تلاش کنید.",
                status_code=429,
                headers={"Retry-After": str(exc.retry_after)},
            ) from exc
        except ratelimit.RateLimitBackendDown as exc:
            raise ApiError(
                "service_unavailable", "سرویس موقتاً در دسترس نیست.", status_code=503
            ) from exc
        except OtpDeliveryUnavailable as exc:
            raise ApiError(
                "otp_delivery_unavailable",
                "ارسال کد در حال حاضر در دسترس نیست.",
                status_code=503,
            ) from exc
        return Response(
            {
                "data": {
                    "challenge_id": str(issued.challenge_id),
                    "expires_in": issued.expires_in,
                    "resend_after": issued.resend_after,
                }
            },
            status=status.HTTP_202_ACCEPTED,
        )
