from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.common.money import InvalidAmount, assert_toman_name, parse_toman


@extend_schema_field({"type": "integer", "format": "int64", "minimum": 0})
class TomanField(serializers.Field):
    """Integer Toman amount for API input/output (D-19).

    Rejects bool/float/Decimal/str and negatives; the serializer attribute name must end with
    ``_toman``. The OpenAPI description always states the unit.
    """

    default_error_messages = {
        "invalid_amount": "مبلغ باید عدد صحیح به تومان باشد.",
        "negative_amount": "مبلغ نمی‌تواند منفی باشد.",
        "amount_out_of_range": "مبلغ از حد مجاز بزرگ‌تر است.",
    }

    def __init__(self, **kwargs):
        kwargs.setdefault("help_text", "مبلغ به تومان (عدد صحیح، بدون اعشار).")
        super().__init__(**kwargs)

    def bind(self, field_name, parent):
        assert_toman_name(field_name)
        super().bind(field_name, parent)

    def to_internal_value(self, data) -> int:
        try:
            return parse_toman(data)
        except InvalidAmount as exc:
            raise serializers.ValidationError(self.error_messages[exc.code], code=exc.code) from exc

    def to_representation(self, value) -> int:
        return parse_toman(value)


class ErrorDetailSerializer(serializers.Serializer):
    field = serializers.CharField()
    code = serializers.CharField()
    message = serializers.CharField()


class ErrorBodySerializer(serializers.Serializer):
    code = serializers.CharField(help_text="کد پایدار خطا (مستقل از زبان).")
    message = serializers.CharField()
    details = ErrorDetailSerializer(many=True)
    request_id = serializers.CharField()


class ErrorResponseSerializer(serializers.Serializer):
    error = ErrorBodySerializer()


class HealthStatusSerializer(serializers.Serializer):
    status = serializers.CharField()


class HealthResponseSerializer(serializers.Serializer):
    data = HealthStatusSerializer()
