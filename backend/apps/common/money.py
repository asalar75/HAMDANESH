"""Money rules (D-19): integer Toman only. Pure Python, no Django imports.

* values are plain ints; bool, float, Decimal and strings are rejected (no silent coercion);
* negative values are rejected (reversals are modelled as separate entries, never negatives);
* upper bound is the PostgreSQL bigint maximum (a technical limit, not a business limit);
* every field/variable holding an amount must be named with the ``_toman`` suffix.
"""

from decimal import Decimal

TOMAN_SUFFIX = "_toman"
MAX_TOMAN = 2**63 - 1  # PostgreSQL bigint


class InvalidAmount(ValueError):
    """Raised for an invalid Toman amount. ``code`` is a stable machine-readable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def parse_toman(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        kind = "float" if isinstance(value, float | Decimal) else type(value).__name__
        raise InvalidAmount(
            "invalid_amount", f"مبلغ باید عدد صحیح به تومان باشد (نوع دریافتی: {kind})."
        )
    if value < 0:
        raise InvalidAmount("negative_amount", "مبلغ نمی‌تواند منفی باشد.")
    if value > MAX_TOMAN:
        raise InvalidAmount("amount_out_of_range", "مبلغ از حد مجاز بزرگ‌تر است.")
    return value


def assert_toman_name(name: str) -> None:
    """Fields/columns holding amounts must end with ``_toman``."""
    if not name.endswith(TOMAN_SUFFIX):
        raise ValueError(f"Amount field {name!r} must end with {TOMAN_SUFFIX!r} (D-19).")
