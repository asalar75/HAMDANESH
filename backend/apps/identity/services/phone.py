"""Phone normalization to E.164 (docs/DATABASE.md: ``phone_e164``)."""

import re

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_E164 = re.compile(r"^\+[1-9]\d{7,14}$")  # '+' + at most 15 digits => fits varchar(16)


class InvalidPhone(ValueError):
    pass


def normalize_phone(raw: str) -> str:
    """Return the E.164 form. Accepts Persian/Arabic digits, spaces/dashes and the Iranian
    national form ``09xxxxxxxxx`` (converted to ``+989xxxxxxxxx``). Raises InvalidPhone."""
    value = re.sub(r"[\s\-()]", "", raw.translate(_DIGITS))
    if value.startswith("00"):
        value = "+" + value[2:]
    if re.fullmatch(r"09\d{9}", value):
        value = "+98" + value[1:]
    if not _E164.fullmatch(value):
        raise InvalidPhone("invalid phone number")
    return value
