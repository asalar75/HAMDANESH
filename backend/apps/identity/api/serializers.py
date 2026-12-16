import re
import unicodedata
import zoneinfo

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


# ----------------------------------------------------------------------------- /me (M2.6)
_LOCALE_RE = re.compile(r"^[a-z]{2}(-[A-Z]{2})?$")
# bidi override/embedding/isolate controls: visual spoofing of names (ZWNJ U+200C stays allowed)
_BIDI_CONTROLS = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
_TZ_NAME_RE = re.compile(r"^[A-Za-z0-9_+\-/]{1,64}$")
_BIO_MAX = 1000  # DB column is unbounded text; the cap is a proposal (docs/DECISIONS.md §2)


class _StrictText(serializers.CharField):
    """Text field that accepts ONLY JSON strings (DRF's CharField would coerce 123 -> "123"),
    trims, refuses control/surrogate characters, maps blank to ``None`` when nullable."""

    default_error_messages = {
        "invalid": "مقدار باید متن باشد.",
        "max_length": "طول مقدار بیش از حد مجاز است.",
        "control_chars": "کاراکتر غیرمجاز.",
        "null": "این فیلد نمی‌تواند خالی باشد.",
    }

    def __init__(self, *, multiline: bool = False, **kwargs):
        self.multiline = multiline
        super().__init__(**kwargs)

    def run_validators(self, value):
        if value is not None:  # blank is normalised to None; length is also checked explicitly
            super().run_validators(value)

    def run_validation(self, data=serializers.empty):
        if data is None:
            if not self.allow_null:
                self.fail("null")
            return None
        # bypass CharField's blank handling: blank is normalised in to_internal_value
        return serializers.Field.run_validation(self, data)

    def to_internal_value(self, data):
        if not isinstance(data, str):
            self.fail("invalid")
        if len(data) > self.max_length * 4:  # cheap bound BEFORE any per-character work
            self.fail("max_length")
        value = unicodedata.normalize("NFC", data).strip()
        allowed = ("\n", "\t", "\r") if self.multiline else ()
        visible = False
        for ch in value:
            category = unicodedata.category(ch)
            if (category in ("Cc", "Cs", "Zl", "Zp") and ch not in allowed) or ch in _BIDI_CONTROLS:
                self.fail("control_chars")
            if category != "Cf" and not ch.isspace():
                visible = True  # ZWNJ/ZWJ (Cf) stay legal inside Persian text, but not alone
        if len(value) > self.max_length:
            self.fail("max_length")
        if value and not visible:
            self.fail("control_chars")
        if not value:
            if not self.allow_null:
                self.fail("null")
            return None
        return value


class ProfileUpdateSerializer(serializers.Serializer):
    """PATCH /me body. Unknown AND read-only fields are refused (no silent mass assignment)."""

    display_name = _StrictText(max_length=120, required=False, allow_null=True)
    first_name = _StrictText(max_length=80, required=False, allow_null=True)
    last_name = _StrictText(max_length=80, required=False, allow_null=True)
    bio = _StrictText(max_length=_BIO_MAX, multiline=True, required=False, allow_null=True)
    locale = _StrictText(max_length=10, required=False, allow_null=False)
    timezone = _StrictText(max_length=64, required=False, allow_null=False)

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError(
                {
                    "non_field_errors": [
                        serializers.ErrorDetail("بدنه باید یک شیء JSON باشد.", "invalid")
                    ]
                }
            )
        errors = {
            str(key): [
                serializers.ErrorDetail(
                    "فیلد ناشناخته یا غیرقابل‌ویرایش.",
                    code="read_only" if key in _READ_ONLY_NAMES else "unknown_field",
                )
            ]
            for key in data
            if key not in self.fields
        }
        if errors:
            raise serializers.ValidationError(errors)
        if not data:
            raise serializers.ValidationError(
                {"non_field_errors": [serializers.ErrorDetail("حداقل یک فیلد لازم است.", "empty")]}
            )
        return super().to_internal_value(data)

    def validate_locale(self, value):
        if not _LOCALE_RE.match(value):
            raise serializers.ValidationError("locale نامعتبر است.", code="invalid_locale")
        return value

    def validate_timezone(self, value):
        try:
            if not _TZ_NAME_RE.match(value):
                raise ValueError
            zoneinfo.ZoneInfo(value)
        except (ValueError, zoneinfo.ZoneInfoNotFoundError, OSError):
            raise serializers.ValidationError(
                "timezone نامعتبر است.", code="invalid_timezone"
            ) from None
        return value


_READ_ONLY_NAMES = frozenset(
    {
        "id", "phone", "phone_e164", "phone_verified", "status", "roles", "is_staff",
        "country_code", "avatar_file_id", "created_at", "updated_at", "last_login_at",
        "deleted_at",
    }
)  # fmt: skip


class ProfileSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    display_name = serializers.CharField(allow_null=True)
    first_name = serializers.CharField(allow_null=True)
    last_name = serializers.CharField(allow_null=True)
    bio = serializers.CharField(allow_null=True)
    locale = serializers.CharField()
    timezone = serializers.CharField()
    country_code = serializers.CharField()
    phone_verified = serializers.BooleanField()
    roles = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField()


class ProfileResponseSerializer(serializers.Serializer):
    data = ProfileSerializer()
