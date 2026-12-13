"""Login = verified OTP + new session (M2.3). Orchestrates otp.verify_otp and sessions."""

import uuid
from dataclasses import dataclass

from apps.identity.models import User

from . import otp, sessions


@dataclass(frozen=True)
class LoginResult:
    tokens: sessions.TokenPair
    user: User
    is_new: bool


def login_with_otp(
    *, challenge_id: uuid.UUID, code: str, ip: str | None, user_agent: str | None
) -> LoginResult:
    """Exactly one session is created, and only after the OTP verified; failures create none.

    verify_otp commits its own attempt counters (a wrong guess must always cost an attempt), so
    it cannot share one outer transaction with session creation; a crash between the two leaves a
    consumed challenge and no session (the user simply requests a new code).
    """
    verified = otp.verify_otp(challenge_id=challenge_id, code=code)
    user = User.objects.get(id=verified.user_id)
    pair = sessions.create_session(user=user, ip=ip, user_agent=user_agent)
    return LoginResult(pair, user, verified.is_new)
