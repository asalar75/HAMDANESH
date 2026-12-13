"""Sessions, refresh rotation and access authentication against real PostgreSQL (M2.3; P-06)."""

import logging
import threading
import uuid
from datetime import timedelta

import pytest
from django.db import connection, connections
from django.utils import timezone

from apps.identity.models import RefreshTokenHistory, Session, User
from apps.identity.services import auth, otp, sessions, tokens
from apps.identity.services.delivery import FakeOtpDelivery

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
PHONE = "+989121234567"


@pytest.fixture
def user():
    return User.objects.create(phone_e164=PHONE)


def login(user_obj=None):
    return sessions.create_session(user=user_obj, ip="203.0.113.9", user_agent="pytest-agent")


def run_threads(target, count):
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


# ------------------------------------------------------------------ login
def test_otp_login_creates_exactly_one_session_and_tokens(otp_env, user):
    issued = otp.request_otp(phone_e164=PHONE, purpose="login", ip="203.0.113.9")
    result = auth.login_with_otp(
        challenge_id=issued.challenge_id,
        code=FakeOtpDelivery.last_code(PHONE),
        ip="203.0.113.9",
        user_agent="ua",
    )
    assert Session.objects.count() == 1
    assert result.tokens.refresh_token and result.tokens.expires_in == 900
    claims = tokens.decode_access_token(result.tokens.access_token)
    assert claims.user_id == user.id and claims.session_id == result.tokens.session_id


def test_failed_or_replayed_otp_creates_no_session(otp_env, user):
    issued = otp.request_otp(phone_e164=PHONE, purpose="login", ip="203.0.113.9")
    real = FakeOtpDelivery.last_code(PHONE)
    wrong = f"{(int(real) + 1) % 10**6:06d}"
    with pytest.raises(otp.OtpInvalid):
        auth.login_with_otp(challenge_id=issued.challenge_id, code=wrong, ip=None, user_agent=None)
    assert Session.objects.count() == 0
    auth.login_with_otp(challenge_id=issued.challenge_id, code=real, ip=None, user_agent=None)
    with pytest.raises(otp.OtpInvalid):  # replay of the consumed OTP
        auth.login_with_otp(challenge_id=issued.challenge_id, code=real, ip=None, user_agent=None)
    assert Session.objects.count() == 1


# ------------------------------------------------------------------ storage / logs
def test_only_hashes_are_stored_and_raw_tokens_never_logged(user, caplog):
    caplog.set_level(logging.DEBUG)
    first = login(user)
    second = sessions.rotate_refresh_token(refresh_token=first.refresh_token)
    with pytest.raises(sessions.InvalidRefreshToken):  # replay => security event log line
        sessions.rotate_refresh_token(refresh_token=first.refresh_token)
    raw = [first.refresh_token, second.refresh_token, first.access_token, second.access_token]
    dump = ""
    with connection.cursor() as cursor:
        for table in ("identity_sessions", "identity_refresh_token_history"):
            cursor.execute(f"SELECT row_to_json(t)::text FROM {table} t")  # noqa: S608
            dump += " ".join(row[0] for row in cursor.fetchall())
    for secret in raw:
        assert secret not in dump and secret not in caplog.text
    assert tokens.hash_refresh_token(second.refresh_token) in dump  # hashes are what is stored
    assert "refresh_reuse_detected" in caplog.text


# ------------------------------------------------------------------ rotation
def test_rotation_consumes_old_token_and_issues_a_working_new_one(user):
    first = login(user)
    second = sessions.rotate_refresh_token(refresh_token=first.refresh_token)
    assert second.refresh_token != first.refresh_token and second.session_id == first.session_id
    third = sessions.rotate_refresh_token(refresh_token=second.refresh_token)
    assert third.refresh_token not in (first.refresh_token, second.refresh_token)
    session = Session.objects.get()
    assert session.revoked_at is None
    assert session.refresh_token_hash == tokens.hash_refresh_token(third.refresh_token)
    assert session.previous_refresh_hash == tokens.hash_refresh_token(second.refresh_token)


def test_replay_of_old_tokens_across_several_rotations_revokes_the_session(user):
    t1 = login(user)
    t2 = sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    t3 = sessions.rotate_refresh_token(refresh_token=t2.refresh_token)
    t4 = sessions.rotate_refresh_token(refresh_token=t3.refresh_token)
    assert RefreshTokenHistory.objects.count() == 3
    # t1 is THREE generations old: previous_refresh_hash alone could not have detected this.
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    session = Session.objects.get()
    assert session.revoked_at is not None and session.revoke_reason == "refresh_reuse"
    with pytest.raises(sessions.InvalidRefreshToken):  # the legitimate current token is dead too
        sessions.rotate_refresh_token(refresh_token=t4.refresh_token)


def test_replay_of_the_immediately_previous_token_revokes(user):
    t1 = login(user)
    sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    assert Session.objects.get().revoke_reason == "refresh_reuse"


def test_unknown_token_is_invalid_and_does_not_touch_sessions(user):
    login(user)
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=tokens.new_refresh_token())
    assert Session.objects.get().revoked_at is None


def test_expired_session_cannot_refresh(user):
    t1 = login(user)
    Session.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)


def test_revoked_session_cannot_refresh(user):
    t1 = login(user)
    assert sessions.revoke_session(user=user, session_id=t1.session_id)
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)


@pytest.mark.parametrize("status", ["suspended", "banned", "deactivated"])
def test_restricted_user_cannot_refresh_and_session_is_revoked(user, status):
    t1 = login(user)
    User.objects.filter(id=user.id).update(status=status)
    with pytest.raises(sessions.AccountRestricted):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    assert Session.objects.get().revoke_reason == "account_restricted"


def test_session_lifetime_is_absolute_rotation_does_not_extend_it(user, settings):
    settings.REFRESH_TOKEN_TTL_SECONDS = 1000
    t1 = login(user)
    expires = Session.objects.get().expires_at
    sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    assert Session.objects.get().expires_at == expires


def test_default_absolute_lifetime_is_30_days(user):
    before = timezone.now()
    login(user)
    delta = Session.objects.get().expires_at - before
    assert timedelta(days=30) <= delta <= timedelta(days=30, seconds=5)


def test_rotation_after_absolute_deadline_is_refused_even_if_rotated_before(user):
    t1 = login(user)
    t2 = sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    Session.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=t2.refresh_token)
    with pytest.raises(sessions.InvalidSession):
        sessions.authenticate_access_token(t2.access_token)


def test_access_token_never_outlives_the_session_deadline(user, settings):
    settings.REFRESH_TOKEN_TTL_SECONDS = 60
    settings.ACCESS_TOKEN_TTL_SECONDS = 900
    t1 = login(user)
    assert t1.expires_in <= 60
    t2 = sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    assert t2.expires_in <= 60


def test_deactivated_refresh_revokes_session_for_good(user):
    t1 = login(user)
    User.objects.filter(id=user.id).update(status="deactivated")
    with pytest.raises(sessions.AccountRestricted):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)
    User.objects.filter(id=user.id).update(status="active")  # reactivation must not resurrect it
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=t1.refresh_token)


def test_deactivated_access_token_is_refused_and_session_revoked(user):
    pair = login(user)
    User.objects.filter(id=user.id).update(status="deactivated")
    with pytest.raises(sessions.AccountRestricted):
        sessions.authenticate_access_token(pair.access_token)
    s = Session.objects.get()
    assert s.revoked_at is not None and s.revoke_reason == "account_restricted"


# ------------------------------------------------------------------ concurrency
def test_concurrent_refreshes_with_one_token_leave_no_live_token(user):
    first = login(user)

    def attempt():
        try:
            return sessions.rotate_refresh_token(refresh_token=first.refresh_token)
        except sessions.InvalidRefreshToken as exc:
            return exc

    results = run_threads(attempt, 12)
    won = [r for r in results if isinstance(r, sessions.TokenPair)]
    assert len(results) == 12 and len(won) == 1  # exactly one winner, deterministic
    # The 11 losers presented a consumed token => replay => the whole session is revoked, so even
    # the winner's brand-new token is dead: never two live tokens, never a surviving fork.
    assert Session.objects.get().revoked_at is not None
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=won[0].refresh_token)


def test_two_concurrent_refreshes_race_is_safe_for_many_rounds(user):
    for _ in range(5):
        Session.objects.all().delete()
        first = login(user)

        def attempt(first=first):
            try:
                return sessions.rotate_refresh_token(refresh_token=first.refresh_token)
            except sessions.InvalidRefreshToken as exc:
                return exc

        results = run_threads(attempt, 2)
        won = [r for r in results if isinstance(r, sessions.TokenPair)]
        assert len(won) == 1
        live = Session.objects.filter(revoked_at__isnull=True).count()
        assert live == 0  # the loser's replay killed the session; no two tokens remain valid


# ------------------------------------------------------------------ access authentication
def test_access_token_authenticates_and_checks_user_and_session(user):
    pair = login(user)
    auth_ctx = sessions.authenticate_access_token(pair.access_token)
    assert auth_ctx.user.id == user.id and auth_ctx.session_id == pair.session_id


def test_revoked_session_invalidates_access_token_immediately(user):
    pair = login(user)
    sessions.revoke_session(user=user, session_id=pair.session_id)
    with pytest.raises(sessions.InvalidSession):
        sessions.authenticate_access_token(pair.access_token)


def test_expired_session_and_replay_revocation_invalidate_access_token(user):
    pair = login(user)
    Session.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
    with pytest.raises(sessions.InvalidSession):
        sessions.authenticate_access_token(pair.access_token)


def test_replay_revocation_also_kills_the_access_token(user):
    pair = login(user)
    sessions.rotate_refresh_token(refresh_token=pair.refresh_token)
    with pytest.raises(sessions.InvalidRefreshToken):
        sessions.rotate_refresh_token(refresh_token=pair.refresh_token)
    with pytest.raises(sessions.InvalidSession):
        sessions.authenticate_access_token(pair.access_token)


@pytest.mark.parametrize("status", ["suspended", "banned", "deactivated"])
def test_restricted_user_access_token_is_refused(user, status):
    pair = login(user)
    User.objects.filter(id=user.id).update(status=status)
    with pytest.raises(sessions.AccountRestricted):
        sessions.authenticate_access_token(pair.access_token)


def test_token_with_mismatched_user_and_session_is_refused(user):
    other = User.objects.create(phone_e164="+989129999999")
    pair = login(user)
    forged, _ = tokens.issue_access_token(user_id=other.id, session_id=pair.session_id)
    with pytest.raises(sessions.InvalidSession):
        sessions.authenticate_access_token(forged)


def test_unknown_session_id_is_refused(user):
    forged, _ = tokens.issue_access_token(user_id=user.id, session_id=uuid.uuid4())
    with pytest.raises(sessions.InvalidSession):
        sessions.authenticate_access_token(forged)


# ------------------------------------------------------------------ revoke / list
def test_cannot_revoke_another_users_session(user):
    other = User.objects.create(phone_e164="+989129999999")
    theirs = login(other)
    assert sessions.revoke_session(user=user, session_id=theirs.session_id) is False
    assert Session.objects.get(id=theirs.session_id).revoked_at is None


def test_list_shows_only_own_active_sessions(user):
    other = User.objects.create(phone_e164="+989129999999")
    mine = login(user)
    dead = login(user)
    sessions.revoke_session(user=user, session_id=dead.session_id)
    login(other)
    listed = sessions.list_active_sessions(user=user)
    assert [s.id for s in listed] == [mine.session_id]


def test_db_constraints_refresh_hash_is_unique(user):
    pair = login(user)
    from django.db import IntegrityError

    with pytest.raises(IntegrityError):
        Session.objects.create(
            user=user,
            refresh_token_hash=tokens.hash_refresh_token(pair.refresh_token),
            last_used_at=timezone.now(),
            expires_at=timezone.now(),
        )
