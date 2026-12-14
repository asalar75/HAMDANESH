"""P-23: user creation and the default-role grant commit together or not at all."""

import pytest

from apps.identity.models import OtpChallenge, User
from apps.identity.services import otp, ratelimit
from apps.identity.services.delivery import FakeOtpDelivery
from apps.rbac.models import UserRole
from apps.rbac.services import access
from tests.rbac_helpers import seed

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]
PHONE = "+989121234599"


@pytest.fixture(autouse=True)
def _env(otp_env):
    seed()
    return otp_env


def _issue():
    for key in ratelimit._client().scan_iter("otp:cool:*"):
        ratelimit._client().delete(key)
    issued = otp.request_otp(phone_e164=PHONE, purpose="login", ip="203.0.113.7")
    return issued.challenge_id, FakeOtpDelivery.last_code(PHONE)


def test_failure_while_granting_the_default_role_rolls_back_the_whole_login(monkeypatch):
    challenge_id, code = _issue()

    def boom(**kwargs):
        raise RuntimeError("simulated failure while granting")

    monkeypatch.setattr(access, "_create_grant", boom)
    with pytest.raises(RuntimeError):
        otp.verify_otp(challenge_id=challenge_id, code=code)
    assert User.objects.count() == 0 and UserRole.objects.count() == 0
    assert OtpChallenge.objects.get(id=challenge_id).consumed_at is None  # code still usable
    monkeypatch.undo()
    result = otp.verify_otp(challenge_id=challenge_id, code=code)  # retry succeeds, with the role
    assert access.active_role_codes(result.user_id) == ["client"]
