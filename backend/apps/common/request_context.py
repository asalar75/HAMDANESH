"""Request-ID context shared by middleware and logging (no Django imports; unit-testable)."""

import logging
import re
import uuid
from contextvars import ContextVar

HEADER_NAME = "X-Request-ID"
# Accept only safe, bounded values; anything else is replaced to prevent log injection.
_VALID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{7,63}$")

_current: ContextVar[str] = ContextVar("request_id", default="-")


def resolve_request_id(incoming: str | None) -> str:
    """Return the incoming id if it is well-formed, else a fresh UUIDv4 string."""
    if incoming and _VALID.fullmatch(incoming):
        return incoming
    return str(uuid.uuid4())


def set_request_id(value: str):
    return _current.set(value)


def reset_request_id(token) -> None:
    _current.reset(token)


def get_request_id() -> str:
    return _current.get()


class RequestIDFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id()
        return True
