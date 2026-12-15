"""OTP issue/verify (M2.2). docs/SECURITY.md §2, docs/DATABASE.md §2, docs/API.md §9.1.

* The code is 6 random digits (CSPRNG); only ``HMAC-SHA256(key, challenge_id:phone:code)`` is
  stored; compared in constant time; single use; short TTL; attempt cap enforced under a row
  lock and by a DB CHECK constraint.
* Verification does NOT issue tokens: sessions/refresh tokens are M2.3 (gate P-06).
"""

import hashlib
import hmac
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.common.contracts import audit as audit_port
from apps.identity.models import OtpChallenge, User
from apps.rbac.services import access as rbac_access

from . import ratelimit
from .delivery import OtpDeliveryUnavailable, get_delivery

logger = logging.getLogger(__name__)

SUPPORTED_PURPOSES = (OtpChallenge.Purpose.LOGIN,)  # others need an authenticated user (M2.3+)


class OtpError(Exception):
    code = "otp_error"


class OtpInvalid(OtpError):
    """Wrong/expired/used/unknown challenge: deliberately indistinguishable to the caller."""

    code = "otp_invalid"


class OtpAttemptsExceeded(OtpError):
    code = "otp_attempts_exceeded"


class AccountRestricted(OtpError):
    code = "account_restricted"


@dataclass(frozen=True)
class OtpIssued:
    challenge_id: uuid.UUID
    expires_in: int
    resend_after: int


@dataclass(frozen=True)
class VerifiedPhone:
    user_id: uuid.UUID
    is_new: bool


def _digest(challenge_id: uuid.UUID, phone: str, code: str) -> str:
    key = settings.OTP_HMAC_KEY.encode()
    return hmac.new(key, f"{challenge_id}:{phone}:{code}".encode(), hashlib.sha256).hexdigest()


def _fingerprint(value: str | None) -> str | None:
    return hashlib.sha256(value.encode()).hexdigest() if value else None


def _security(kind: str, severity: str, **details) -> None:
    audit_port.emit_security_event(
        audit_port.SecurityEventData(kind=kind, severity=severity, details=details)
    )


def request_otp(
    *, phone_e164: str, purpose: str, ip: str | None, device_fingerprint: str | None = None
) -> OtpIssued:
    """Issue and deliver an OTP. The outcome never depends on whether the phone has a user."""
    if purpose not in SUPPORTED_PURPOSES:
        raise ValueError("unsupported OTP purpose")
    delivery = get_delivery()
    delivery.ensure_available()  # fail closed BEFORE spending rate-limit budget / creating rows
    try:
        ratelimit.check_request_allowed(phone_e164, ip)  # raises Limited / RateLimitBackendDown
    except ratelimit.Limited as exc:
        _security("rate_limited", "warning", scope="otp_request", reason=str(exc.reason)[:40])
        raise

    now = timezone.now()
    challenge_id = uuid.uuid4()
    code = f"{secrets.randbelow(10**6):06d}"
    with transaction.atomic():
        # A new challenge supersedes older live ones, so guesses cannot be spread across them.
        OtpChallenge.objects.filter(
            phone_e164=phone_e164, purpose=purpose, consumed_at__isnull=True, expires_at__gt=now
        ).update(expires_at=now)
        OtpChallenge.objects.create(
            id=challenge_id,
            phone_e164=phone_e164,
            purpose=purpose,
            code_hash=_digest(challenge_id, phone_e164, code),
            max_attempts=settings.OTP_MAX_ATTEMPTS,
            expires_at=now + timedelta(seconds=settings.OTP_TTL_SECONDS),
            request_ip=ip,
            device_fingerprint_hash=_fingerprint(device_fingerprint),
        )
    try:
        delivery.send(phone_e164, code, purpose)
    except Exception as exc:
        OtpChallenge.objects.filter(id=challenge_id).update(expires_at=timezone.now())
        logger.warning("otp delivery failed challenge=%s (%s)", challenge_id, type(exc).__name__)
        raise OtpDeliveryUnavailable("delivery failed") from exc
    logger.info("otp issued challenge=%s", challenge_id)  # never the code or the phone
    return OtpIssued(challenge_id, settings.OTP_TTL_SECONDS, settings.OTP_RESEND_AFTER_SECONDS)


def verify_otp(*, challenge_id: uuid.UUID, code: str) -> VerifiedPhone:
    """Check ``code`` against the challenge; on success consume it and get-or-create the user."""
    now = timezone.now()
    outcome: str
    result: VerifiedPhone | None = None
    phone = ""
    failed_attempts: int | None = None  # set only when a wrong code was really compared
    with transaction.atomic():
        challenge = OtpChallenge.objects.select_for_update().filter(id=challenge_id).first()
        if challenge is None or challenge.consumed_at is not None or challenge.expires_at <= now:
            outcome = "invalid"
        elif challenge.attempts >= challenge.max_attempts:
            outcome = "exceeded"
        else:
            phone = challenge.phone_e164
            challenge.attempts += 1  # counted before comparing: a wrong guess always costs one
            expected = _digest(challenge.id, challenge.phone_e164, code)
            if hmac.compare_digest(expected, challenge.code_hash):
                challenge.consumed_at = now
                challenge.save(update_fields=["attempts", "consumed_at"])
                result, restricted = _login_user(challenge.phone_e164, now)
                outcome = "restricted" if restricted else "ok"
            else:
                challenge.save(update_fields=["attempts"])
                outcome = "exceeded" if challenge.attempts >= challenge.max_attempts else "invalid"
                failed_attempts = challenge.attempts
                if outcome == "exceeded":
                    phone = challenge.phone_e164
    if outcome == "ok" and result is not None:
        return result
    if outcome == "restricted":
        raise AccountRestricted()
    if failed_attempts is not None:  # one event per real wrong guess; never the code/phone
        if outcome == "exceeded":
            _security("otp_locked", "warning", attempts=failed_attempts)
        else:
            _security("otp_failed", "info", attempts=failed_attempts)
    if outcome == "exceeded":
        if phone:
            try:
                ratelimit.lock_phone(phone)
            except ratelimit.RateLimitBackendDown:
                logger.warning("otp lock not recorded: redis unavailable")
        raise OtpAttemptsExceeded()
    raise OtpInvalid()


def _login_user(phone: str, now) -> tuple[VerifiedPhone, bool]:
    user, created = User.objects.get_or_create(phone_e164=phone)
    if user.status in (
        User.Status.SUSPENDED,
        User.Status.BANNED,
        User.Status.DEACTIVATED,
    ):
        return VerifiedPhone(user.id, False), True
    update = ["last_login_at", "updated_at"]
    user.last_login_at = now
    if user.phone_verified_at is None:
        user.phone_verified_at = now
        update.append("phone_verified_at")
    user.save(update_fields=update)
    rbac_access.ensure_default_client_role(user.id)  # P-23: default role, repaired on every login
    return VerifiedPhone(user.id, created), False
