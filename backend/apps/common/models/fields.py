from django.core import validators
from django.db import models

from apps.common.money import MAX_TOMAN, assert_toman_name


class TomanAmountField(models.BigIntegerField):
    """Integer Toman amount (D-19). The attribute name must end with ``_toman``; never negative."""

    default_validators = [
        validators.MinValueValidator(0),
        validators.MaxValueValidator(MAX_TOMAN),
    ]

    def contribute_to_class(self, cls, name, private_only=False):
        assert_toman_name(name)
        super().contribute_to_class(cls, name, private_only=private_only)
