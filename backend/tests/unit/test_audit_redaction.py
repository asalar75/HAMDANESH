"""Metadata allowlist/limits (pure logic; no database)."""

import uuid

import pytest

from apps.audit.services.redaction import MAX_JSON_BYTES, MAX_KEYS, AuditValidationError, sanitize

OK = {"role": "client", "attempts": 3, "flag": True, "nothing": None, "rid": uuid.uuid4()}


def test_scalars_are_accepted_and_uuids_stringified():
    out = sanitize(OK)
    assert out["attempts"] == 3 and out["flag"] is True and out["nothing"] is None
    assert out["rid"] == str(OK["rid"])


def test_none_and_empty_are_empty():
    assert sanitize(None) == {} and sanitize({}) == {}


@pytest.mark.parametrize(
    "key",
    [
        "otp",
        "otp_code",
        "access_token",
        "refresh_token",
        "token_hash",
        "client_secret",
        "password",
        "phone",
        "phone_e164",
        "mobile",
        "card_number",
        "pan",
        "authorization",
        "cookie",
        "credential_id",
        "document_text",
        "national_id",
        "signature",
        "cvv",
        "sha_hash",
    ],
)
def test_forbidden_key_names_are_rejected(key):
    with pytest.raises(AuditValidationError):
        sanitize({key: "x"})


@pytest.mark.parametrize("key", ["Role", "1abc", "a-b", "", "a" * 41, "a b", "سلام"])
def test_invalid_key_shapes_are_rejected(key):
    with pytest.raises(AuditValidationError):
        sanitize({key: "x"})


@pytest.mark.parametrize(
    "value",
    [
        "+989121234567",
        "09121234567",
        "9121234567",
        "123456",
        "4111111111111111",
        "aaaaaaaa.bbbbbbbb.cccccccc",
        "A" * 32,
        "0123456789abcdef0123456789abcdef",
        "x" * 201,
    ],
)
def test_secret_or_pii_looking_values_are_rejected_without_echo(value):
    with pytest.raises(AuditValidationError) as exc:
        sanitize({"note": value})
    assert value not in str(exc.value)


@pytest.mark.parametrize("value", [1.5, b"x", [1], {"a": 1}, object(), {1, 2}])
def test_non_scalar_types_are_rejected(value):
    with pytest.raises(AuditValidationError):
        sanitize({"note": value})


def test_size_limits():
    sanitize({f"k{i}": 1 for i in range(MAX_KEYS)})
    with pytest.raises(AuditValidationError):
        sanitize({f"k{i}": 1 for i in range(MAX_KEYS + 1)})
    big = {f"k{i}": "y" * 199 for i in range(MAX_KEYS)}
    assert MAX_KEYS * 199 > MAX_JSON_BYTES
    with pytest.raises(AuditValidationError):
        sanitize(big)


def test_non_dict_is_rejected():
    with pytest.raises(AuditValidationError):
        sanitize(["a"])


def test_uuid_strings_are_allowed_but_not_arbitrary_long_dashed_strings():
    assert sanitize({"session_id": str(uuid.uuid4())})
    with pytest.raises(AuditValidationError):
        sanitize({"note": str(uuid.uuid4()) + "-extra-secret-material"})


@pytest.mark.parametrize("value", [9123456789, 123456, 4111111111111111, -123456, 10**5])
def test_large_integers_cannot_smuggle_otps_phones_or_cards(value):
    with pytest.raises(AuditValidationError):
        sanitize({"count": value})
    assert sanitize({"count": 99_999}) == {"count": 99_999}


@pytest.mark.parametrize(
    "value", ["0912 345 6789", "+98-912-345-6789", "(0912)345.6789", "۰۹۱۲۳۴۵۶۷۸۹", "١٢٣٤٥٦"]
)
def test_formatted_and_non_latin_digit_values_are_rejected(value):
    with pytest.raises(AuditValidationError):
        sanitize({"note": value})


@pytest.mark.parametrize(
    "key",
    ["email", "user_email", "address", "sheba", "iban", "nid", "ip", "full_name", "birth_date"],
)
def test_more_pii_key_names_are_forbidden(key):
    with pytest.raises(AuditValidationError):
        sanitize({key: "x"})
