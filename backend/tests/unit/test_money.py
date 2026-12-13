from decimal import Decimal

import pytest

from apps.common.money import MAX_TOMAN, InvalidAmount, assert_toman_name, parse_toman

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("value", [0, 1, 150_000, MAX_TOMAN])
def test_valid_amounts(value):
    assert parse_toman(value) == value


@pytest.mark.parametrize(
    ("value", "code"),
    [
        (1.5, "invalid_amount"),
        (10.0, "invalid_amount"),
        (Decimal("10"), "invalid_amount"),
        ("100", "invalid_amount"),
        (True, "invalid_amount"),
        (None, "invalid_amount"),
        (-1, "negative_amount"),
        (MAX_TOMAN + 1, "amount_out_of_range"),
    ],
)
def test_invalid_amounts(value, code):
    with pytest.raises(InvalidAmount) as info:
        parse_toman(value)
    assert info.value.code == code


def test_name_must_end_with_toman():
    assert_toman_name("price_toman")
    for bad in ("price", "amount", "price_toman_x", "toman"):
        with pytest.raises(ValueError, match="_toman"):
            assert_toman_name(bad)
