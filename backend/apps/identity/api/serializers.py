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
