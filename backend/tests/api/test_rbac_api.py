"""RBAC through the HTTP layer: roles in login, no self-assignment, gated views, IDOR."""

import json

import pytest
from django.test import Client, override_settings

from apps.identity.models import User
from apps.identity.services import sessions
from apps.rbac.models import UserRole
from apps.rbac.services import access
from tests.api.test_auth_session_api import BASE, do_login, post
from tests.rbac_helpers import grant_direct, make_actor, make_user, seed

pytestmark = [pytest.mark.api, pytest.mark.django_db]
URLS = override_settings(ROOT_URLCONF="tests.api.rbac_urls")


@pytest.fixture(autouse=True)
def _env(otp_env):
    seed()
    return otp_env


def token_for(user):
    return sessions.create_session(user=user, ip="203.0.113.9", user_agent="pytest").access_token


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------- roles in the login response
def test_new_user_gets_the_default_client_role_exactly_once():
    data = do_login()
    assert data["user"]["is_new"] is True and data["user"]["roles"] == ["client"]
    row = UserRole.objects.get()
    assert row.role.code == "client" and row.granted_by_id is None  # explicit system grant
    again = do_login()
    assert again["user"]["is_new"] is False and again["user"]["roles"] == ["client"]
    assert UserRole.objects.count() == 1  # a second login does not duplicate


def test_login_returns_only_the_users_active_roles():
    do_login("+989121110001")
    user = User.objects.get(phone_e164="+989121110001")
    grant_direct(user, "expert", revoked=True)
    grant_direct(user, "verifier")
    data = do_login("+989121110001")
    assert data["user"]["is_new"] is False
    assert data["user"]["roles"] == ["client", "verifier"]  # revoked `expert` is absent


def test_login_repairs_a_missing_initial_client_grant():
    do_login("+989121110006")
    UserRole.objects.all().delete()  # simulate an incomplete initial assignment
    assert do_login("+989121110006")["user"]["roles"] == ["client"]


def test_revoked_client_role_is_not_regranted_by_a_later_login():
    do_login("+989121110002")
    UserRole.objects.update(revoked_at=UserRole.objects.get().granted_at)
    assert do_login("+989121110002")["user"]["roles"] == []
    assert do_login("+989121110002")["user"]["roles"] == []
    assert UserRole.objects.count() == 1


def test_roles_of_one_user_never_leak_into_another_users_login():
    do_login("+989121110003")
    admin_like = User.objects.get(phone_e164="+989121110003")
    grant_direct(admin_like, "super_admin")
    data = do_login("+989121110004")
    assert data["user"]["roles"] == ["client"]  # only its own default role


def test_restricted_account_gets_no_default_role_and_no_session():
    do_login("+989121110007")
    UserRole.objects.all().delete()
    User.objects.update(status="suspended")
    from apps.identity.services import ratelimit
    from apps.identity.services.delivery import FakeOtpDelivery

    for key in ratelimit._client().scan_iter("otp:cool:*"):
        ratelimit._client().delete(key)
    challenge = post("/otp/request", {"phone": "+989121110007"}).json()["data"]["challenge_id"]
    response = post(
        "/otp/verify",
        {"challenge_id": challenge, "code": FakeOtpDelivery.last_code("+989121110007")},
    )
    assert response.status_code == 403 and UserRole.objects.count() == 0


# ---------------------------------------------------------------- no self-assignment path
@pytest.mark.parametrize("field", ["roles", "role", "role_code", "is_staff", "permissions"])
def test_verify_ignores_role_fields_supplied_by_the_client(field):
    from apps.identity.services import ratelimit
    from apps.identity.services.delivery import FakeOtpDelivery

    for key in ratelimit._client().scan_iter("otp:cool:*"):
        ratelimit._client().delete(key)
    phone = "+989121110005"
    challenge = post("/otp/request", {"phone": phone}).json()["data"]["challenge_id"]
    code = FakeOtpDelivery.last_code(phone)
    response = Client().post(
        f"{BASE}/otp/verify",
        data=json.dumps(
            {"challenge_id": challenge, "code": code, field: ["super_admin", "finance_admin"]}
        ),
        content_type="application/json",
    )
    assert response.status_code == 200
    assert response.json()["data"]["user"]["roles"] == ["client"]  # never what the client sent
    user = User.objects.get(phone_e164=phone)
    assert user.is_staff is False
    assert list(UserRole.objects.filter(user=user).values_list("role__code", flat=True)) == [
        "client"
    ]


def test_openapi_exposes_no_role_mutation_endpoint():
    schema = json.loads(
        Client().get("/api/v1/schema/", headers={"Accept": "application/json"}).content
    )
    for path_ in schema["paths"]:
        assert "role" not in path_.lower() and "permission" not in path_.lower(), path_
    roles_prop = schema["components"]["schemas"]["VerifiedUser"]["properties"]["roles"]
    assert roles_prop["type"] == "array"


# ---------------------------------------------------------------- DRF permission + service re-check
@URLS
def test_drf_permission_allows_only_active_holders_of_the_permission():
    holder, other = make_actor(["rbac.role.read"]), make_user()
    c = Client()
    assert c.get("/api/v1/test/rbac/read", headers=auth(token_for(holder))).status_code == 200
    denied = c.get("/api/v1/test/rbac/read", headers=auth(token_for(other)))
    assert denied.status_code == 403 and denied.json()["error"]["code"] == "permission_denied"
    assert c.get("/api/v1/test/rbac/read").status_code == 401  # no credentials at all


@URLS
def test_revoking_the_role_takes_effect_on_the_very_next_request():
    holder = make_actor(["rbac.role.read"])
    tok = token_for(holder)
    assert Client().get("/api/v1/test/rbac/read", headers=auth(tok)).status_code == 200
    UserRole.objects.filter(user=holder).update(revoked_at=UserRole.objects.get().granted_at)
    assert Client().get("/api/v1/test/rbac/read", headers=auth(tok)).status_code == 403


@URLS
def test_anonymous_request_to_a_gated_view_is_denied():
    response = Client().get("/api/v1/test/rbac/anon")
    assert response.status_code in (401, 403)


@URLS
def test_service_layer_refuses_even_when_the_view_only_checks_authentication():
    attacker, victim = make_user(), make_user()
    response = Client().post(
        "/api/v1/test/rbac/assign",
        data=json.dumps({"target": str(attacker.id), "role": "super_admin"}),
        content_type="application/json",
        headers=auth(token_for(attacker)),
    )
    assert response.status_code == 403 and response.json()["error"]["code"] == "permission_denied"
    assert UserRole.objects.count() == 0
    # also for someone else's account (IDOR): still denied
    response = Client().post(
        "/api/v1/test/rbac/assign",
        data=json.dumps({"target": str(victim.id), "role": "client"}),
        content_type="application/json",
        headers=auth(token_for(attacker)),
    )
    assert response.status_code == 403 and UserRole.objects.count() == 0


@URLS
def test_authorised_actor_can_grant_non_privileged_but_privileged_needs_approval():
    admin, target = make_actor(["rbac.role.grant"]), make_user()
    ok = Client().post(
        "/api/v1/test/rbac/assign",
        data=json.dumps({"target": str(target.id), "role": "expert"}),
        content_type="application/json",
        headers=auth(token_for(admin)),
    )
    assert ok.status_code == 200
    for who in (admin, target):  # self-elevation and a privileged grant to someone else
        denied = Client().post(
            "/api/v1/test/rbac/assign",
            data=json.dumps({"target": str(who.id), "role": "super_admin"}),
            content_type="application/json",
            headers=auth(token_for(admin)),
        )
        assert denied.status_code == 403
    assert "super_admin" not in access.active_role_codes(admin.id)
