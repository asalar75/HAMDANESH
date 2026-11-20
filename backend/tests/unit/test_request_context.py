import logging
import uuid

import pytest

from apps.common.request_context import (
    RequestIDFilter,
    get_request_id,
    reset_request_id,
    resolve_request_id,
    set_request_id,
)

pytestmark = pytest.mark.unit


def test_valid_incoming_id_is_kept():
    assert resolve_request_id("req-12345678") == "req-12345678"


@pytest.mark.parametrize(
    "bad", [None, "", "short", "has space in it", "x" * 65, "bad\nnewline-1234", "ok;rm -rf"]
)
def test_invalid_incoming_id_is_replaced_with_uuid4(bad):
    new = resolve_request_id(bad)
    assert new != bad
    assert uuid.UUID(new).version == 4


def test_filter_injects_current_id():
    token = set_request_id("abc-12345678")
    try:
        record = logging.LogRecord("n", logging.INFO, __file__, 1, "m", None, None)
        assert RequestIDFilter().filter(record) is True
        assert record.request_id == "abc-12345678"
    finally:
        reset_request_id(token)
    assert get_request_id() == "-"
