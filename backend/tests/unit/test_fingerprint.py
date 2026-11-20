import uuid

import pytest

from apps.common.fingerprint import backoff_seconds, normalize_key, request_fingerprint

pytestmark = pytest.mark.unit


def test_normalize_key_accepts_only_canonical_uuid4():
    good = str(uuid.uuid4())
    assert normalize_key(good) == good
    assert normalize_key(good.upper()) == good  # case-insensitive input, canonical output


@pytest.mark.parametrize(
    "bad",
    [
        None,
        "",
        "not-a-uuid",
        str(uuid.uuid1()),  # wrong version
        str(uuid.uuid4()).replace("-", ""),  # non-canonical form
        "{" + str(uuid.uuid4()) + "}",
        str(uuid.uuid4()) + " ",
    ],
)
def test_normalize_key_rejects_everything_else(bad):
    assert normalize_key(bad) is None


def test_fingerprint_ignores_json_key_order_and_whitespace():
    a = request_fingerprint("POST", "/p", b'{"a": 1, "b": [1, 2]}')
    b = request_fingerprint("POST", "/p", b'{"b":[1,2],"a":1}')
    assert a == b


@pytest.mark.parametrize(
    ("method", "path", "body", "query"),
    [
        ("PUT", "/p", b'{"a":1}', ""),  # method
        ("POST", "/q", b'{"a":1}', ""),  # path
        ("POST", "/p", b'{"a":2}', ""),  # body value
        ("POST", "/p", b'{"a":1}', "x=1"),  # query string
        ("POST", "/p", b"", ""),  # empty body
    ],
)
def test_fingerprint_changes_when_any_component_changes(method, path, body, query):
    base = request_fingerprint("POST", "/p", b'{"a":1}')
    assert request_fingerprint(method, path, body, query) != base


def test_fingerprint_part_boundaries_are_unambiguous():
    # Without length prefixes these two would concatenate to the same bytes.
    assert request_fingerprint("POST", "/ab", b"c") != request_fingerprint("POST", "/a", b"bc")


def test_fingerprint_handles_non_json_and_invalid_utf8_bodies():
    assert request_fingerprint("POST", "/p", b"\xff\xfe not json")
    assert request_fingerprint("POST", "/p", b"plain") != request_fingerprint(
        "POST", "/p", b"other"
    )


def test_numbers_are_not_conflated_with_strings():
    assert request_fingerprint("POST", "/p", b'{"price_toman": 1}') != request_fingerprint(
        "POST", "/p", b'{"price_toman": "1"}'
    )


@pytest.mark.parametrize(
    ("attempts", "expected"), [(0, 5), (1, 5), (2, 10), (3, 20), (8, 640), (30, 3600)]
)
def test_backoff_is_exponential_and_capped(attempts, expected):
    assert backoff_seconds(attempts, base=5) == expected


def test_backoff_custom_cap():
    assert backoff_seconds(10, base=5, cap=60) == 60
