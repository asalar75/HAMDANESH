import pytest

from apps.identity.services.phone import InvalidPhone, normalize_phone

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("+989121234567", "+989121234567"),
        ("09121234567", "+989121234567"),
        ("0912 123 4567", "+989121234567"),
        ("۰۹۱۲۱۲۳۴۵۶۷", "+989121234567"),
        ("00989121234567", "+989121234567"),
        ("+1 (415) 555-0123", "+14155550123"),
    ],
)
def test_normalizes_to_e164(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["", "abc", "9121234567", "+0123456789", "+98", "+" + "1" * 16])
def test_rejects_invalid(raw):
    with pytest.raises(InvalidPhone):
        normalize_phone(raw)
