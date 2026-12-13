"""OTP service against real PostgreSQL and Redis (M2.2)."""

import logging
import threading
from datetime import timedelta

import pytest
from django.db import IntegrityError, connection, connections
from django.utils import timezone

from apps.identity.models import OtpChallenge, User
from apps.identity.services import otp, ratelimit
from apps.identity.services.delivery import FakeOtpDelivery, OtpDeliveryUnavailable

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
PHONE = "+989121234567"
IP = "203.0.113.7"


@pytest.fixture(autouse=True)
def _env(otp_env):
    return otp_env


def issue(phone=PHONE, clear=True, ip=IP):
    if clear:  # lift the 60 s resend cooldown so a test can issue repeatedly
        for key in ratelimit._client().scan_iter("otp:cool:*"):
            ratelimit._client().delete(key)
    return otp.request_otp(phone_e164=phone, purpose="login", ip=ip)


def code_for(phone=PHONE):
    return FakeOtpDelivery.last_code(phone)


def wrong_code(real):
    return f"{(int(real) + 1) % 10**6:06d}"


# ---------------------------------------------------------------- issue / storage
def test_code_is_six_digits_and_only_its_hmac_is_stored(caplog):
    caplog.set_level(logging.DEBUG)
    issued = issue()
    code = code_for()
    assert len(code) == 6 and code.isdigit()
    row = OtpChallenge.objects.get(id=issued.challenge_id)
    assert len(row.code_hash) == 64 and code not in row.code_hash
    # No plaintext code or phone anywhere in the table or in the logs.
    with connection.cursor() as cursor:
        cursor.execute("SELECT row_to_json(t)::text FROM identity_otp_challenges t")
        assert code not in cursor.fetchone()[0].replace(row.code_hash, "")
    assert code not in caplog.text and PHONE not in caplog.text
    assert row.max_attempts == 5 and (row.expires_at - row.created_at) <= timedelta(seconds=121)


def test_hash_is_bound_to_challenge_and_phone():
    a, b = issue("+989121234567"), issue("+989121234568")
    ha = OtpChallenge.objects.get(id=a.challenge_id).code_hash
    hb = OtpChallenge.objects.get(id=b.challenge_id).code_hash
    assert ha != hb


# ---------------------------------------------------------------- verify
def test_correct_code_logs_in_creates_user_and_is_single_use():
    issued = issue()
    result = otp.verify_otp(challenge_id=issued.challenge_id, code=code_for())
    assert result.is_new is True
    user = User.objects.get(id=result.user_id)
    assert user.phone_e164 == PHONE and user.phone_verified_at and user.last_login_at
    with pytest.raises(otp.OtpInvalid):  # replay of the same correct code
        otp.verify_otp(challenge_id=issued.challenge_id, code=code_for())
    again = issue()
    result2 = otp.verify_otp(challenge_id=again.challenge_id, code=code_for())
    assert result2.is_new is False and result2.user_id == result.user_id


def test_wrong_code_is_rejected_and_counts_an_attempt():
    issued = issue()
    with pytest.raises(otp.OtpInvalid):
        otp.verify_otp(challenge_id=issued.challenge_id, code=wrong_code(code_for()))
    assert OtpChallenge.objects.get(id=issued.challenge_id).attempts == 1
    assert User.objects.count() == 0


def test_expired_code_is_rejected():
    issued = issue()
    OtpChallenge.objects.filter(id=issued.challenge_id).update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )
    with pytest.raises(otp.OtpInvalid):
        otp.verify_otp(challenge_id=issued.challenge_id, code=code_for())


def test_unknown_challenge_is_indistinguishable_from_wrong_code():
    import uuid

    with pytest.raises(otp.OtpInvalid):
        otp.verify_otp(challenge_id=uuid.uuid4(), code="000000")


def test_locks_after_five_failures_even_with_the_correct_code_afterwards():
    issued = issue()
    real = code_for()
    for _ in range(4):
        with pytest.raises(otp.OtpInvalid):
            otp.verify_otp(challenge_id=issued.challenge_id, code=wrong_code(real))
    with pytest.raises(otp.OtpAttemptsExceeded):  # 5th wrong attempt
        otp.verify_otp(challenge_id=issued.challenge_id, code=wrong_code(real))
    with pytest.raises(otp.OtpAttemptsExceeded):  # correct code no longer helps
        otp.verify_otp(challenge_id=issued.challenge_id, code=real)
    assert OtpChallenge.objects.get(id=issued.challenge_id).attempts == 5
    assert User.objects.count() == 0


def test_correct_code_on_the_fifth_attempt_still_succeeds():
    issued = issue()
    real = code_for()
    for _ in range(4):
        with pytest.raises(otp.OtpInvalid):
            otp.verify_otp(challenge_id=issued.challenge_id, code=wrong_code(real))
    assert otp.verify_otp(challenge_id=issued.challenge_id, code=real).is_new is True


def test_new_request_supersedes_the_previous_challenge():
    first = issue()
    first_code = code_for()
    second = issue()
    with pytest.raises(otp.OtpInvalid):
        otp.verify_otp(challenge_id=first.challenge_id, code=first_code)
    assert otp.verify_otp(challenge_id=second.challenge_id, code=code_for()).is_new is True


@pytest.mark.parametrize("status", ["suspended", "banned"])
def test_restricted_account_cannot_log_in(status):
    User.objects.create(phone_e164=PHONE, status=status)
    issued = issue()
    with pytest.raises(otp.AccountRestricted):
        otp.verify_otp(challenge_id=issued.challenge_id, code=code_for())
    assert User.objects.get(phone_e164=PHONE).last_login_at is None


def test_enumeration_resistance_same_outcome_for_known_and_unknown_phone():
    User.objects.create(phone_e164=PHONE)
    known = issue(PHONE)
    unknown = issue("+989129999999")
    assert (known.expires_in, known.resend_after) == (unknown.expires_in, unknown.resend_after)


# ---------------------------------------------------------------- concurrency
def _run_threads(target, count):
    results, barrier = [], threading.Barrier(count)

    def worker():
        try:
            barrier.wait(10)
            results.append(target())
        except Exception as exc:
            results.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=worker) for _ in range(count)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    return results


def test_concurrent_correct_verifications_succeed_exactly_once():
    issued = issue()
    real = code_for()
    results = _run_threads(lambda: otp.verify_otp(challenge_id=issued.challenge_id, code=real), 12)
    ok = [r for r in results if isinstance(r, otp.VerifiedPhone)]
    assert len(ok) == 1
    assert all(isinstance(r, otp.OtpInvalid) for r in results if r not in ok)
    assert User.objects.filter(phone_e164=PHONE).count() == 1


def test_concurrent_wrong_guesses_never_exceed_the_attempt_cap():
    issued = issue()
    bad = wrong_code(code_for())
    results = _run_threads(
        lambda: _swallow(lambda: otp.verify_otp(challenge_id=issued.challenge_id, code=bad)), 20
    )
    assert len(results) == 20
    assert OtpChallenge.objects.get(id=issued.challenge_id).attempts == 5


def _swallow(fn):
    try:
        return fn()
    except otp.OtpError as exc:
        return exc


def test_db_constraint_blocks_attempts_above_cap():
    issued = issue()
    with pytest.raises(IntegrityError):
        OtpChallenge.objects.filter(id=issued.challenge_id).update(attempts=6)


# ---------------------------------------------------------------- rate limiting
def test_resend_cooldown_is_enforced():
    issue()
    with pytest.raises(ratelimit.Limited) as exc:
        issue(clear=False)
    assert exc.value.reason == "resend_cooldown" and 0 < exc.value.retry_after <= 60


def test_concurrent_requests_for_one_phone_pass_the_cooldown_exactly_once():
    def attempt():
        try:
            return otp.request_otp(phone_e164=PHONE, purpose="login", ip=IP)
        except ratelimit.Limited as exc:
            return exc

    results = _run_threads(attempt, 12)
    issued = [r for r in results if isinstance(r, otp.OtpIssued)]
    assert len(results) == 12 and len(issued) == 1
    assert all(r.reason == "resend_cooldown" for r in results if r not in issued)
    assert OtpChallenge.objects.filter(phone_e164=PHONE).count() == 1
    assert len(FakeOtpDelivery.sent) == 1


def test_concurrent_requests_cannot_exceed_the_ip_cap(settings):
    settings.OTP_RATE_IP_PER_HOUR = 3
    phones = [f"+98912000{i:04d}" for i in range(10)]

    def attempt(phone):
        try:
            return otp.request_otp(phone_e164=phone, purpose="login", ip=IP)
        except ratelimit.Limited as exc:
            return exc

    it = iter(phones)
    lock = threading.Lock()

    def next_attempt():
        with lock:
            phone = next(it)
        return attempt(phone)

    results = _run_threads(next_attempt, 10)
    assert sum(isinstance(r, otp.OtpIssued) for r in results) == 3
    assert OtpChallenge.objects.count() == 3


def test_daily_cap_per_phone(settings):
    settings.OTP_RATE_PHONE_PER_DAY = 3
    for _ in range(3):
        issue()
    with pytest.raises(ratelimit.Limited) as exc:
        issue()
    assert exc.value.reason == "phone_daily_cap"


def test_hourly_cap_per_ip(settings):
    settings.OTP_RATE_IP_PER_HOUR = 2
    issue("+989120000001")
    issue("+989120000002")
    with pytest.raises(ratelimit.Limited) as exc:
        issue("+989120000003")
    assert exc.value.reason == "ip_hourly_cap"


def test_exhausted_challenge_locks_the_phone_with_escalating_duration(settings):
    settings.OTP_LOCK_BASE_SECONDS = 60
    durations = []
    for _ in range(3):
        issued = issue(clear=True)
        real = code_for()
        for _ in range(5):
            _swallow(
                lambda i=issued, r=real: otp.verify_otp(
                    challenge_id=i.challenge_id, code=wrong_code(r)
                )
            )
        client = ratelimit._client()
        durations.append(client.ttl(f"otp:lock:{ratelimit._h(PHONE)}"))
        client.delete(f"otp:lock:{ratelimit._h(PHONE)}")  # let the test issue again
    assert 55 <= durations[0] <= 60 and 115 <= durations[1] <= 120 and 235 <= durations[2] <= 240


def test_locked_phone_cannot_request_new_codes():
    ratelimit.lock_phone(PHONE)
    with pytest.raises(ratelimit.Limited) as exc:
        issue()
    assert exc.value.reason == "phone_locked"


def test_redis_down_fails_closed_and_creates_no_challenge(settings):
    settings.REDIS_URL = "redis://127.0.0.1:1/0"
    with pytest.raises(ratelimit.RateLimitBackendDown):
        otp.request_otp(phone_e164=PHONE, purpose="login", ip=IP)
    assert OtpChallenge.objects.count() == 0 and FakeOtpDelivery.sent == []


def test_redis_keys_do_not_contain_the_phone_number(_env):
    issue()
    keys = b" ".join(_env.scan_iter("otp:*")).decode()
    assert "989121234567" not in keys


# ---------------------------------------------------------------- delivery
def test_disabled_delivery_fails_closed_before_any_row_or_rate_budget(settings, _env):
    settings.OTP_DELIVERY_BACKEND = "disabled"
    with pytest.raises(OtpDeliveryUnavailable):
        issue()
    assert OtpChallenge.objects.count() == 0 and list(_env.scan_iter("otp:*")) == []


def test_failed_delivery_expires_the_challenge(monkeypatch):
    def boom(self, phone, code, purpose):
        raise RuntimeError("provider down")

    monkeypatch.setattr(FakeOtpDelivery, "send", boom)
    with pytest.raises(OtpDeliveryUnavailable):
        issue()
    row = OtpChallenge.objects.get()
    assert row.expires_at <= timezone.now()
