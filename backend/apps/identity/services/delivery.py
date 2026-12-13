"""OTP delivery port. OQ-SMS is open: no real provider exists and none may be added here.

* ``disabled`` (default, the only value allowed in production): refuses to send (fail-closed).
* ``fake`` (dev/test only): keeps the code in process memory for tests. It never logs the code
  or the phone number and refuses to run unless ``OTP_FAKE_DELIVERY_ALLOWED`` is true.
"""

from typing import Protocol

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured


class OtpDeliveryUnavailable(Exception):
    """No delivery channel is configured (or it is disabled)."""


class OtpDelivery(Protocol):
    def ensure_available(self) -> None: ...

    def send(self, phone_e164: str, code: str, purpose: str) -> None: ...


class DisabledOtpDelivery:
    def ensure_available(self) -> None:
        raise OtpDeliveryUnavailable("OTP delivery is disabled")

    def send(self, phone_e164: str, code: str, purpose: str) -> None:
        raise OtpDeliveryUnavailable("OTP delivery is disabled")


class FakeOtpDelivery:
    """Test/dev adapter. ``sent`` is class-level so tests can read the last code."""

    sent: list[tuple[str, str, str]] = []  # (phone, code, purpose)

    def __init__(self) -> None:
        if not getattr(settings, "OTP_FAKE_DELIVERY_ALLOWED", False):
            raise ImproperlyConfigured("Fake OTP delivery is not allowed in this environment.")

    def ensure_available(self) -> None:
        return None

    def send(self, phone_e164: str, code: str, purpose: str) -> None:
        self.sent.append((phone_e164, code, purpose))

    @classmethod
    def reset(cls) -> None:
        cls.sent.clear()

    @classmethod
    def last_code(cls, phone_e164: str) -> str | None:
        for phone, code, _ in reversed(cls.sent):
            if phone == phone_e164:
                return code
        return None


def get_delivery() -> OtpDelivery:
    backend = settings.OTP_DELIVERY_BACKEND
    if backend == "disabled":
        return DisabledOtpDelivery()
    if backend == "fake":
        return FakeOtpDelivery()
    raise ImproperlyConfigured(f"Unknown OTP_DELIVERY_BACKEND: {backend!r}")
