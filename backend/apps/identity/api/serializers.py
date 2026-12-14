from rest_framework import serializers

from apps.identity.services.otp import SUPPORTED_PURPOSES
from apps.identity.services.phone import InvalidPhone, normalize_phone


class OtpRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(
        max_length=32, help_text="شمارهٔ موبایل؛ E.164 (مثلاً `+989121234567`) یا `09121234567`."
    )
    purpose = serializers.ChoiceField(choices=list(SUPPORTED_PURPOSES), default="login")

    def validate_phone(self, value: str) -> str:
        try:
            return normalize_phone(value)
        except InvalidPhone as exc:
            raise serializers.ValidationError("شمارهٔ موبایل نامعتبر است.", code="invalid") from exc


class OtpChallengeSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    expires_in = serializers.IntegerField(help_text="ثانیه تا انقضای کد.")
    resend_after = serializers.IntegerField(help_text="ثانیه تا امکان درخواست مجدد.")


class OtpRequestResponseSerializer(serializers.Serializer):
    data = OtpChallengeSerializer()


class DeviceSerializer(serializers.Serializer):
    platform = serializers.ChoiceField(choices=["android", "ios"])
    name = serializers.CharField(max_length=120, required=False, allow_blank=True)


class OtpVerifySerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    code = serializers.RegexField(r"^\d{6}$", help_text="کد ۶ رقمی.")
    # Accepted for contract compatibility; identity_devices is not implemented yet (ignored).
    device = DeviceSerializer(required=False)


class VerifiedUserSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    is_new = serializers.BooleanField()
    roles = serializers.ListField(
        child=serializers.CharField(),
        help_text=(
            "کدهای نقش‌های فعال کاربر (rbac)؛ نقش لغوشده نمی‌آید. "
            "کاربر جدید پس از تأیید OTP به‌طور پیش‌فرض نقش client می‌گیرد."
        ),
    )


class LoginTokensSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    expires_in = serializers.IntegerField(help_text="ثانیه تا انقضای access token.")
    user = VerifiedUserSerializer()


class LoginResponseSerializer(serializers.Serializer):
    data = LoginTokensSerializer()


class RefreshRequestSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(max_length=256)


class RefreshTokensSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    expires_in = serializers.IntegerField()


class RefreshResponseSerializer(serializers.Serializer):
    data = RefreshTokensSerializer()


class SessionItemSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    created_at = serializers.DateTimeField()
    last_used_at = serializers.DateTimeField()
    expires_at = serializers.DateTimeField()
    user_agent = serializers.CharField(allow_null=True)
    is_current = serializers.BooleanField()


class SessionListResponseSerializer(serializers.Serializer):
    data = SessionItemSerializer(many=True)
