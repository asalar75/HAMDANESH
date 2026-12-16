import uuid

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.api.serializers import ErrorResponseSerializer
from apps.common.exceptions import ApiError
from apps.identity.services import auth, otp, profile, ratelimit, sessions
from apps.identity.services.delivery import OtpDeliveryUnavailable
from apps.rbac.services import access

from .authentication import BearerJWTAuthentication
from .serializers import (
    LoginResponseSerializer,
    OtpRequestResponseSerializer,
    OtpRequestSerializer,
    OtpVerifySerializer,
    ProfileResponseSerializer,
    ProfileUpdateSerializer,
    RefreshRequestSerializer,
    RefreshResponseSerializer,
    SessionListResponseSerializer,
)

_ME_MAX_BODY_BYTES = 16 * 1024  # 6 short fields + bio<=1000 chars fit easily


class OtpRequestView(APIView):
    """POST /api/v1/auth/otp/request — same response whether or not the phone has an account."""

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


def _client_ip(request) -> str | None:
    return request.META.get("REMOTE_ADDR")


class OtpVerifyView(APIView):
    """POST /api/v1/auth/otp/verify — verifies the code and issues the tokens (one new session)."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes: list = []

    @extend_schema(
        operation_id="auth_otp_verify",
        summary="تأیید OTP و دریافت توکن‌ها",
        request=OtpVerifySerializer,
        responses={
            200: LoginResponseSerializer,
            400: ErrorResponseSerializer,
            403: ErrorResponseSerializer,
            429: ErrorResponseSerializer,
        },
        tags=["auth"],
    )
    def post(self, request):
        serializer = OtpVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            result = auth.login_with_otp(
                challenge_id=data["challenge_id"],
                code=data["code"],
                ip=_client_ip(request),
                user_agent=request.headers.get("User-Agent"),
            )
        except otp.OtpInvalid as exc:
            raise ApiError("otp_invalid", "کد نامعتبر یا منقضی است.") from exc
        except otp.OtpAttemptsExceeded as exc:
            raise ApiError(
                "otp_attempts_exceeded",
                "تعداد تلاش‌ها بیش از حد مجاز است؛ کد جدید درخواست کنید.",
                status_code=429,
            ) from exc
        except otp.AccountRestricted as exc:
            raise ApiError(
                "account_restricted", "دسترسی این حساب محدود شده است.", status_code=403
            ) from exc
        pair = result.tokens
        return Response(
            {
                "data": {
                    "access_token": pair.access_token,
                    "refresh_token": pair.refresh_token,
                    "expires_in": pair.expires_in,
                    "user": {
                        "id": str(result.user.id),
                        "is_new": result.is_new,
                        "roles": access.active_role_codes(result.user.id),
                    },
                }
            }
        )


class TokenRefreshView(APIView):
    """POST /api/v1/auth/token/refresh — rotation; replaying a consumed token revokes."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes: list = []

    @extend_schema(
        operation_id="auth_token_refresh",
        summary="چرخش refresh token",
        request=RefreshRequestSerializer,
        responses={
            200: RefreshResponseSerializer,
            401: ErrorResponseSerializer,
            403: ErrorResponseSerializer,
        },
        tags=["auth"],
    )
    def post(self, request):
        serializer = RefreshRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            pair = sessions.rotate_refresh_token(
                refresh_token=serializer.validated_data["refresh_token"]
            )
        except sessions.InvalidRefreshToken as exc:
            raise ApiError(
                "invalid_refresh_token", "refresh token نامعتبر است.", status_code=401
            ) from exc
        except sessions.AccountRestricted as exc:
            raise ApiError(
                "account_restricted", "دسترسی این حساب محدود شده است.", status_code=403
            ) from exc
        return Response(
            {
                "data": {
                    "access_token": pair.access_token,
                    "refresh_token": pair.refresh_token,
                    "expires_in": pair.expires_in,
                }
            }
        )


class _Authenticated(APIView):
    permission_classes = [IsAuthenticated]
    authentication_classes = [BearerJWTAuthentication]
    throttle_classes: list = []


class LogoutView(_Authenticated):
    @extend_schema(
        operation_id="auth_logout",
        summary="خروج از نشست جاری",
        request=None,
        responses={204: None, 401: ErrorResponseSerializer},
        tags=["auth"],
    )
    def post(self, request):
        sessions.revoke_session(user=request.user, session_id=request.auth.session_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class SessionListView(_Authenticated):
    @extend_schema(
        operation_id="auth_sessions_list",
        summary="فهرست نشست‌های فعال من",
        responses={200: SessionListResponseSerializer, 401: ErrorResponseSerializer},
        tags=["auth"],
    )
    def get(self, request):
        current = request.auth.session_id
        items = [
            {
                "id": str(s.id),
                "created_at": s.created_at,
                "last_used_at": s.last_used_at,
                "expires_at": s.expires_at,
                "user_agent": s.user_agent,
                "is_current": s.id == current,
            }
            for s in sessions.list_active_sessions(user=request.user)
        ]
        return Response({"data": items})


class SessionDetailView(_Authenticated):
    @extend_schema(
        operation_id="auth_sessions_revoke",
        summary="ابطال یکی از نشست‌های من",
        parameters=[OpenApiParameter("session_id", str, OpenApiParameter.PATH)],
        responses={204: None, 401: ErrorResponseSerializer, 404: ErrorResponseSerializer},
        tags=["auth"],
    )
    def delete(self, request, session_id: uuid.UUID):
        # Someone else's session is indistinguishable from a missing one (no IDOR oracle).
        if not sessions.revoke_session(
            user=request.user, session_id=session_id, reason="revoked_by_user"
        ):
            raise ApiError("not_found", "یافت نشد.", status_code=404)
        return Response(status=status.HTTP_204_NO_CONTENT)


def _enforce_body_limit(request) -> None:
    """Cap the PATCH body at ``_ME_MAX_BODY_BYTES`` by what is actually read, not by the header.

    Content-Length is only a fast pre-check: it may be absent or wrong (chunked/streaming, ASGI,
    proxies). The real guard reads at most limit+1 bytes from the stream; anything longer is 413
    before any parser, serializer or service runs. The bounded bytes are then handed back to DRF
    so it parses exactly what was read.
    """
    http_request = request._request
    try:
        declared = int(http_request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        declared = 0
    if declared > _ME_MAX_BODY_BYTES:
        raise ApiError("payload_too_large", "حجم درخواست بیش از حد مجاز است.", status_code=413)
    raw = http_request.read(_ME_MAX_BODY_BYTES + 1)
    if len(raw) > _ME_MAX_BODY_BYTES:
        raise ApiError("payload_too_large", "حجم درخواست بیش از حد مجاز است.", status_code=413)
    http_request._body = raw  # DRF re-reads it via request.body (stream already consumed)
    http_request.META["CONTENT_LENGTH"] = str(len(raw))


class MeView(_Authenticated):
    """GET/PATCH /api/v1/me — the caller's own profile (no id in the URL, so no IDOR surface)."""

    @extend_schema(
        operation_id="me_get",
        summary="پروفایل من",
        responses={
            200: ProfileResponseSerializer,
            401: ErrorResponseSerializer,
            403: ErrorResponseSerializer,
        },
        tags=["me"],
    )
    def get(self, request):
        return Response({"data": profile.read_profile(request.user)})

    @extend_schema(
        operation_id="me_update",
        summary="ویرایش پروفایل من",
        request=ProfileUpdateSerializer,
        responses={
            200: ProfileResponseSerializer,
            400: ErrorResponseSerializer,
            401: ErrorResponseSerializer,
            403: ErrorResponseSerializer,
        },
        tags=["me"],
    )
    def patch(self, request):
        _enforce_body_limit(request)
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user, _changed = profile.update_profile(
                user_id=request.user.id, changes=dict(serializer.validated_data)
            )
        except sessions.AccountRestricted as exc:
            raise ApiError(
                "account_restricted", "دسترسی این حساب محدود شده است.", status_code=403
            ) from exc
        except profile.UserNotFound as exc:  # removed between authentication and the update
            raise ApiError("unauthenticated", "احراز هویت نامعتبر است.", status_code=401) from exc
        return Response({"data": profile.read_profile(user)})
