"""End-to-end auth API (M2.3): verify -> refresh -> logout/sessions, through the HTTP layer."""

import json
import uuid
from datetime import timedelta

import jwt
import pytest
from django.test import Client
from django.utils import timezone

from apps.identity.models import Session, User
from apps.identity.services import ratelimit, sessions, tokens
from apps.identity.services.delivery import FakeOtpDelivery

pytestmark = [pytest.mark.api, pytest.mark.django_db]
BASE = "/api/v1/auth"


@pytest.fixture(autouse=True)
def _env(otp_env):
    return otp_env


def post(path, body=None, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return Client().post(
        f"{BASE}{path}",
        data=json.dumps(body or {}),
        content_type="application/json",
        headers=headers,
    )


def get(path, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return Client().get(f"{BASE}{path}", headers=headers)


def delete(path, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    return Client().delete(f"{BASE}{path}", headers=headers)


def do_login(phone="+989121234567", ua="pytest-ua"):
    for key in ratelimit._client().scan_iter("otp:cool:*"):
        ratelimit._client().delete(key)
    challenge = post("/otp/request", {"phone": phone}).json()["data"]["challenge_id"]
    code = FakeOtpDelivery.last_code(phone)
    response = Client().post(
        f"{BASE}/otp/verify",
        data=json.dumps({"challenge_id": challenge, "code": code}),
        content_type="application/json",
        headers={"User-Agent": ua},
    )
    assert response.status_code == 200, response.content
    return response.json()["data"]


# ---------------------------------------------------------------- verify
def test_verify_issues_tokens_and_exactly_one_session():
    data = do_login()
    assert set(data) == {"access_token", "refresh_token", "expires_in", "user"}
    assert data["expires_in"] == 900
    assert data["user"]["is_new"] is True and data["user"]["roles"] == []
    assert Session.objects.count() == 1
    assert Session.objects.get().user_agent == "pytest-ua"


def test_verify_wrong_code_is_400_without_session_or_tokens():
    challenge = post("/otp/request", {"phone": "+989121234567"}).json()["data"]["challenge_id"]
    real = FakeOtpDelivery.last_code("+989121234567")
    wrong = f"{(int(real) + 1) % 10**6:06d}"
    response = post("/otp/verify", {"challenge_id": challenge, "code": wrong})
    assert response.status_code == 400 and response.json()["error"]["code"] == "otp_invalid"
    assert "token" not in response.content.decode().replace("otp_invalid", "")
    assert Session.objects.count() == 0


def test_verify_locks_after_five_wrong_codes_429():
    challenge = post("/otp/request", {"phone": "+989121234567"}).json()["data"]["challenge_id"]
    real = FakeOtpDelivery.last_code("+989121234567")
    wrong = f"{(int(real) + 1) % 10**6:06d}"
    codes = [post("/otp/verify", {"challenge_id": challenge, "code": wrong}).status_code]
    codes += [
        post("/otp/verify", {"challenge_id": challenge, "code": wrong}).status_code
        for _ in range(4)
    ]
    assert codes == [400, 400, 400, 400, 429]
    assert post("/otp/verify", {"challenge_id": challenge, "code": real}).status_code == 429
    assert Session.objects.count() == 0


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"challenge_id": "x", "code": "123456"},
        {"challenge_id": str(uuid.uuid4()), "code": "12"},
    ],
)
def test_verify_validation_errors(body):
    response = post("/otp/verify", body)
    assert response.status_code == 400 and response.json()["error"]["code"] == "validation_error"


@pytest.mark.parametrize("status", ["suspended", "banned", "deactivated"])
def test_verify_for_restricted_user_is_403_and_creates_no_session(status):
    User.objects.create(phone_e164="+989121234567", status=status)
    challenge = post("/otp/request", {"phone": "+989121234567"}).json()["data"]["challenge_id"]
    code = FakeOtpDelivery.last_code("+989121234567")
    response = post("/otp/verify", {"challenge_id": challenge, "code": code})
    assert response.status_code == 403 and response.json()["error"]["code"] == "account_restricted"
    assert Session.objects.count() == 0


# ---------------------------------------------------------------- authentication
def test_protected_endpoint_requires_a_valid_bearer_token():
    for token_header in (None, "Basic abc", "Bearer", "Bearer garbage.token.value"):
        headers = {"Authorization": token_header} if token_header else {}
        response = Client().get(f"{BASE}/sessions", headers=headers)
        assert response.status_code == 401
        assert response["WWW-Authenticate"] == "Bearer"
        assert response.json()["error"]["code"] == "unauthenticated"


def test_expired_access_token_is_401(settings):
    data = do_login()
    claims = tokens.decode_access_token(data["access_token"])
    past = timezone.now() - timedelta(hours=1)
    expired = jwt.encode(
        {
            "sub": str(claims.user_id),
            "sid": str(claims.session_id),
            "iat": past,
            "exp": past + timedelta(minutes=1),
            "iss": settings.JWT_ISSUER,
            "aud": settings.JWT_AUDIENCE,
            "jti": str(uuid.uuid4()),
        },
        settings.JWT_SIGNING_KEY,
        algorithm="HS256",
        headers={"kid": settings.JWT_KEY_ID},
    )
    assert get("/sessions", expired).status_code == 401


@pytest.mark.parametrize("status", ["suspended", "banned", "deactivated"])
def test_restricted_user_with_valid_access_token_gets_403(status):
    data = do_login()
    User.objects.update(status=status)
    response = get("/sessions", data["access_token"])
    assert response.status_code == 403 and response.json()["error"]["code"] == "account_restricted"


# ---------------------------------------------------------------- refresh
def test_refresh_rotates_and_old_token_is_dead():
    data = do_login()
    response = post("/token/refresh", {"refresh_token": data["refresh_token"]})
    assert response.status_code == 200
    new = response.json()["data"]
    assert set(new) == {"access_token", "refresh_token", "expires_in"}
    assert new["refresh_token"] != data["refresh_token"]
    assert get("/sessions", new["access_token"]).status_code == 200
    replay = post("/token/refresh", {"refresh_token": data["refresh_token"]})
    assert replay.status_code == 401 and replay.json()["error"]["code"] == "invalid_refresh_token"
    # The replay revoked the whole session: neither new token nor access token works any more.
    assert post("/token/refresh", {"refresh_token": new["refresh_token"]}).status_code == 401
    assert get("/sessions", new["access_token"]).status_code == 401


def test_refresh_with_unknown_or_malformed_token_is_401_or_400():
    assert post("/token/refresh", {"refresh_token": "nope"}).status_code == 401
    assert post("/token/refresh", {}).status_code == 400


@pytest.mark.parametrize("status", ["suspended", "banned", "deactivated"])
def test_refresh_for_restricted_user_is_403(status):
    data = do_login()
    User.objects.update(status=status)
    response = post("/token/refresh", {"refresh_token": data["refresh_token"]})
    assert response.status_code == 403


def test_error_responses_never_contain_tokens():
    data = do_login()
    replay_body = post("/token/refresh", {"refresh_token": data["refresh_token"] + "x"}).content
    assert data["refresh_token"].encode() not in replay_body


# ---------------------------------------------------------------- logout / sessions
def test_logout_revokes_current_session_and_access_token():
    data = do_login()
    assert post("/logout", token=data["access_token"]).status_code == 204
    assert get("/sessions", data["access_token"]).status_code == 401
    assert post("/token/refresh", {"refresh_token": data["refresh_token"]}).status_code == 401


def test_sessions_list_marks_current_and_hides_secrets():
    first = do_login(ua="first")
    second = do_login(ua="second")  # same user, second device
    response = get("/sessions", second["access_token"])
    items = response.json()["data"]
    assert response.status_code == 200 and len(items) == 2
    assert [i["is_current"] for i in items].count(True) == 1
    flat = response.content.decode()
    assert first["refresh_token"] not in flat and "hash" not in flat
    assert all(
        set(i) == {"id", "created_at", "last_used_at", "expires_at", "user_agent", "is_current"}
        for i in items
    )


def test_user_can_revoke_another_of_their_sessions():
    first = do_login(ua="first")
    second = do_login(ua="second")
    other_id = next(
        i["id"]
        for i in get("/sessions", second["access_token"]).json()["data"]
        if not i["is_current"]
    )
    assert delete(f"/sessions/{other_id}", second["access_token"]).status_code == 204
    assert get("/sessions", first["access_token"]).status_code == 401  # that one is gone
    assert get("/sessions", second["access_token"]).status_code == 200


def test_idor_user_cannot_revoke_or_see_another_users_session():
    alice = do_login("+989121111111")
    bob = do_login("+989122222222")
    alice_session = sessions.list_active_sessions(
        user=User.objects.get(phone_e164="+989121111111")
    )[0]
    response = delete(f"/sessions/{alice_session.id}", bob["access_token"])
    assert response.status_code == 404  # indistinguishable from "missing"
    assert delete(f"/sessions/{uuid.uuid4()}", bob["access_token"]).status_code == 404
    assert get("/sessions", alice["access_token"]).status_code == 200  # untouched
    listed = get("/sessions", bob["access_token"]).json()["data"]
    assert len(listed) == 1 and listed[0]["id"] != str(alice_session.id)


def test_endpoints_reject_unauthenticated():
    assert post("/logout").status_code == 401
    assert delete(f"/sessions/{uuid.uuid4()}").status_code == 401


# ---------------------------------------------------------------- OpenAPI
def test_openapi_documents_session_endpoints_and_bearer_scheme():
    schema = json.loads(
        Client().get("/api/v1/schema/", headers={"Accept": "application/json"}).content
    )
    paths = schema["paths"]
    for path in ("/otp/verify", "/token/refresh", "/logout", "/sessions", "/sessions/{session_id}"):
        assert f"/api/v1/auth{path}" in paths
    assert "bearerAuth" in schema["components"]["securitySchemes"]
    assert {"200", "400", "403", "429"} <= set(
        paths["/api/v1/auth/otp/verify"]["post"]["responses"]
    )
    assert "currency" not in json.dumps(schema)
