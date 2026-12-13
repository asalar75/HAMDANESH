import json

import pytest
from django.test import Client

from apps.identity.models import OtpChallenge, User
from apps.identity.services.delivery import FakeOtpDelivery

pytestmark = [pytest.mark.api, pytest.mark.django_db]
URL = "/api/v1/auth/otp/request"


@pytest.fixture(autouse=True)
def _env(otp_env):
    return otp_env


def post(body, **extra):
    return Client().post(URL, data=json.dumps(body), content_type="application/json", **extra)


def test_returns_202_with_contract_shape_and_never_the_code():
    response = post({"phone": "09121234567"})
    assert response.status_code == 202
    data = response.json()["data"]
    assert set(data) == {"challenge_id", "expires_in", "resend_after"}
    assert (data["expires_in"], data["resend_after"]) == (120, 60)
    code = FakeOtpDelivery.last_code("+989121234567")
    assert code and code not in response.content.decode()


def test_same_response_shape_for_existing_and_unknown_phone():
    User.objects.create(phone_e164="+989121234567")
    known = post({"phone": "+989121234567"})
    unknown = post({"phone": "+989129999999"})
    assert known.status_code == unknown.status_code == 202
    assert known.json()["data"].keys() == unknown.json()["data"].keys()


@pytest.mark.parametrize("body", [{}, {"phone": "abc"}, {"phone": "+989121234567", "purpose": "x"}])
def test_invalid_input_is_400_validation_error(body):
    response = post(body)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_second_request_within_cooldown_is_429_with_retry_after():
    assert post({"phone": "+989121234567"}).status_code == 202
    response = post({"phone": "+989121234567"})
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"
    assert 0 < int(response["Retry-After"]) <= 60


def test_delivery_disabled_is_503_and_creates_nothing(settings):
    settings.OTP_DELIVERY_BACKEND = "disabled"
    response = post({"phone": "+989121234567"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "otp_delivery_unavailable"
    assert OtpChallenge.objects.count() == 0


def test_redis_down_is_503_service_unavailable(settings):
    settings.REDIS_URL = "redis://127.0.0.1:1/0"
    response = post({"phone": "+989121234567"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"
    assert OtpChallenge.objects.count() == 0


def test_verify_endpoint_is_not_exposed_until_session_decision_p06():
    response = post({"challenge_id": "x", "code": "123456"})
    assert Client().post("/api/v1/auth/otp/verify").status_code == 404
    assert response.status_code == 400


def test_openapi_documents_the_endpoint():
    schema = json.loads(
        Client().get("/api/v1/schema/", headers={"Accept": "application/json"}).content
    )
    op = schema["paths"][URL]["post"]
    assert {"202", "400", "429", "503"} <= set(op["responses"])
    assert "/api/v1/auth/otp/verify" not in schema["paths"]
    assert "currency" not in json.dumps(schema)
