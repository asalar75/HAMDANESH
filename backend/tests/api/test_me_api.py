"""GET/PATCH /api/v1/me (M2.6): auth, strict input, mass assignment, IDOR, audit, schema."""

import json
import uuid

import pytest
from django.db import connection
from django.test import Client

from apps.audit.models import AuditEvent
from apps.identity.models import User
from apps.identity.services import sessions
from tests.rbac_helpers import grant_direct, seed

pytestmark = [pytest.mark.api, pytest.mark.django_db]
URL = "/api/v1/me"
PHONE_A, PHONE_B = "+989121110001", "+989121110002"


@pytest.fixture(autouse=True)
def _seed():
    seed()


def make(phone=PHONE_A, **kw) -> tuple[User, str]:
    user = User.objects.create(phone_e164=phone, **kw)
    pair = sessions.create_session(user=user, ip="203.0.113.9", user_agent="pytest")
    return user, pair.access_token


def call(method, token=None, body=None, raw=None, path=URL):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    data = raw if raw is not None else json.dumps(body if body is not None else {})
    fn = getattr(Client(), method)
    if method in ("get", "delete"):
        return fn(path, headers=headers)
    return fn(path, data=data, content_type="application/json", headers=headers)


def patch(token, body):
    return call("patch", token, body)


def audit_rows():
    return list(AuditEvent.objects.filter(action="identity.profile.update"))


# ------------------------------------------------------------------ authentication
@pytest.mark.parametrize("method", ["get", "patch", "delete", "put", "post"])
def test_unauthenticated_requests_are_rejected_with_401(method):
    r = call(method, None, {"display_name": "x"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthenticated"


@pytest.mark.parametrize("token", ["garbage", "a.b.c", "Bearer x", " "])
def test_invalid_tokens_are_401(token):
    assert call("get", token).status_code == 401
    assert call("patch", token, {"display_name": "x"}).status_code == 401


@pytest.mark.parametrize("status", ["suspended", "banned", "deactivated"])
def test_restricted_accounts_get_403_account_restricted_from_the_authenticator(status):
    user, token = make()
    User.objects.filter(id=user.id).update(status=status)
    r = call("get", token)  # the first refusal also revokes the session (existing M2.3 rule)
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_restricted"
    assert call("get", token).status_code == 401
    other, other_token = make(PHONE_B)
    User.objects.filter(id=other.id).update(status=status)
    r = patch(other_token, {"display_name": "x"})
    assert r.status_code == 403 and r.json()["error"]["code"] == "account_restricted"
    assert User.objects.get(id=other.id).display_name is None
    assert not audit_rows()


# ------------------------------------------------------------------ GET
def test_get_returns_exactly_the_closed_profile_shape_and_no_sensitive_fields():
    user, token = make(display_name="علی", bio="سلام")
    grant_direct(user, "client")
    r = call("get", token)
    assert r.status_code == 200
    data = r.json()["data"]
    assert set(data) == {
        "id", "display_name", "first_name", "last_name", "bio", "locale", "timezone",
        "country_code", "phone_verified", "roles", "created_at",
    }  # fmt: skip
    assert data["id"] == str(user.id) and data["display_name"] == "علی" and data["bio"] == "سلام"
    assert data["roles"] == ["client"] and data["phone_verified"] is False
    assert data["locale"] == "fa" and data["timezone"] == "Asia/Tehran"
    body = r.content.decode()
    assert PHONE_A not in body and "9121110001" not in body
    for forbidden in ("status", "is_staff", "last_login", "deleted_at", "avatar", "phone_e164"):
        assert forbidden not in data


def test_roles_come_from_active_grants_only():
    user, token = make()
    grant_direct(user, "client")
    grant_direct(user, "expert", revoked=True)
    assert call("get", token).json()["data"]["roles"] == ["client"]


# ------------------------------------------------------------------ PATCH success
def test_patch_updates_fields_trims_and_returns_the_fresh_profile():
    user, token = make()
    r = patch(token, {"display_name": "  Ali  ", "first_name": "علی", "bio": "line1\nline2"})
    assert r.status_code == 200, r.content
    d = r.json()["data"]
    assert d["display_name"] == "Ali" and d["first_name"] == "علی" and d["bio"] == "line1\nline2"
    row = User.objects.get(id=user.id)
    assert (row.display_name, row.first_name, row.bio) == ("Ali", "علی", "line1\nline2")
    assert row.updated_at > row.created_at
    assert call("get", token).json()["data"]["display_name"] == "Ali"


def test_patch_can_clear_optional_fields_with_null_or_blank():
    user, token = make(display_name="x", first_name="y", last_name="z", bio="b")
    r = patch(token, {"display_name": None, "first_name": "   ", "last_name": "", "bio": None})
    assert r.status_code == 200
    row = User.objects.get(id=user.id)
    assert (row.display_name, row.first_name, row.last_name, row.bio) == (None,) * 4


def test_patch_locale_and_timezone():
    user, token = make()
    assert patch(token, {"locale": "en-US", "timezone": "Europe/Berlin"}).status_code == 200
    row = User.objects.get(id=user.id)
    assert (row.locale, row.timezone) == ("en-US", "Europe/Berlin")


# ------------------------------------------------------------------ PATCH validation
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"display_name": 123},
        {"display_name": True},
        {"display_name": ["a"]},
        {"display_name": {"a": 1}},
        {"display_name": "x" * 121},
        {"first_name": "x" * 81},
        {"last_name": "x" * 81},
        {"bio": "x" * 1001},
        {"display_name": "a\x00b"},
        {"display_name": "a\nb"},
        {"first_name": "a\tb"},
        {"bio": "a\x07b"},
        {"locale": None},
        {"locale": ""},
        {"locale": "farsi"},
        {"locale": "FA"},
        {"locale": "fa_IR"},
        {"locale": 5},
        {"timezone": None},
        {"timezone": "Mars/Base"},
        {"timezone": "asia/tehran"},
        {"timezone": 5},
        {"timezone": "../../etc/passwd"},
        {"display_name": "\u200d"},
        {"display_name": "\u200b"},
        {"display_name": "\u2060 \u200c"},
        {"display_name": "ali\u202ebob"},
        {"first_name": "x\u2066y"},
        {"display_name": "a\u2028b"},
        {"bio": "a\u2029b"},
        {"display_name": "x" * 600},
        {"bio": "y" * 5000},
    ],
)
def test_invalid_input_is_400_validation_error_and_changes_nothing(body):
    user, token = make(display_name="keep")
    r = patch(token, body)
    assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error"
    assert r.json()["error"]["details"]
    assert User.objects.get(id=user.id).display_name == "keep"
    assert not audit_rows()


@pytest.mark.parametrize("raw", ["[]", '"str"', "123", "null", "{bad json", ""])
def test_non_object_or_malformed_bodies_are_400(raw):
    _, token = make()
    r = call("patch", token, raw=raw)
    assert r.status_code == 400


def test_persian_zwnj_is_legitimate_and_names_are_nfc_normalised():
    user, token = make()
    r = patch(token, {"display_name": "می\u200cخواهم", "first_name": "e\u0301"})
    assert r.status_code == 200, r.content
    row = User.objects.get(id=user.id)
    assert row.display_name == "می\u200cخواهم" and row.first_name == "\u00e9"  # NFC
    # the same name in decomposed form is NOT a change: no second audit event
    assert patch(token, {"first_name": "e\u0301"}).status_code == 200
    assert len(audit_rows()) == 1


def test_oversized_body_is_refused_before_parsing():
    user, token = make(display_name="keep")
    r = call("patch", token, raw=json.dumps({"bio": "x" * 60_000}))
    assert r.status_code == 413 and r.json()["error"]["code"] == "payload_too_large"
    assert User.objects.get(id=user.id).display_name == "keep" and not audit_rows()


def test_duplicate_json_keys_follow_last_wins_and_are_validated_as_such():
    user, token = make()
    r = call("patch", token, raw='{"display_name": "first", "display_name": "second"}')
    assert r.status_code == 200 and User.objects.get(id=user.id).display_name == "second"
    r = call("patch", token, raw='{"display_name": "ok", "display_name": 5}')
    assert r.status_code == 400


def test_user_removed_between_auth_and_update_is_401_not_500(monkeypatch):
    from apps.identity.services import profile

    user, token = make()

    def gone(**_kw):
        raise profile.UserNotFound()

    monkeypatch.setattr(profile, "update_profile", gone)
    r = patch(token, {"display_name": "x"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthenticated"
    assert user.id


# ------------------------------------------------------------------ mass assignment
@pytest.mark.parametrize(
    "field,value",
    [
        ("id", str(uuid.uuid4())), ("phone", "+989129999999"), ("phone_e164", "+989129999999"),
        ("phone_verified", True), ("status", "banned"), ("roles", ["super_admin"]),
        ("is_staff", True), ("country_code", "US"), ("avatar_file_id", str(uuid.uuid4())),
        ("created_at", "2000-01-01T00:00:00Z"), ("updated_at", "2000-01-01T00:00:00Z"),
        ("last_login_at", "2000-01-01T00:00:00Z"), ("deleted_at", "2000-01-01T00:00:00Z"),
        ("is_superuser", True), ("permissions", ["rbac.role.grant"]), ("unknown", "x"),
    ],
)  # fmt: skip
def test_read_only_and_unknown_fields_are_rejected_even_next_to_valid_ones(field, value):
    user, token = make(display_name="keep")
    before = User.objects.filter(id=user.id).values().get()
    r = patch(token, {"display_name": "changed", field: value})
    assert r.status_code == 400 and r.json()["error"]["code"] == "validation_error"
    assert any(d["field"] == field for d in r.json()["error"]["details"])
    assert User.objects.filter(id=user.id).values().get() == before  # nothing was applied
    assert not audit_rows()


def test_roles_cannot_be_escalated_through_me():
    _, token = make()
    patch(token, {"roles": ["super_admin"], "status": "active"})
    assert call("get", token).json()["data"]["roles"] == []


# ------------------------------------------------------------------ IDOR
def test_users_only_ever_touch_their_own_record():
    a, token_a = make(PHONE_A, display_name="A")
    b, token_b = make(PHONE_B, display_name="B")
    assert call("get", token_a).json()["data"]["id"] == str(a.id)
    assert call("get", token_b).json()["data"]["id"] == str(b.id)
    # an id supplied anywhere (body, query, path, header) never redirects the operation
    r = patch(token_a, {"id": str(b.id), "display_name": "hacked"})
    assert r.status_code == 400
    r = Client().patch(
        f"{URL}?id={b.id}&user_id={b.id}",
        data=json.dumps({"display_name": "mine"}),
        content_type="application/json",
        headers={"Authorization": f"Bearer {token_a}", "X-User-Id": str(b.id)},
    )
    assert r.status_code == 200 and r.json()["data"]["id"] == str(a.id)
    assert call("get", token_a, path=f"{URL}/{b.id}").status_code == 404
    assert User.objects.get(id=b.id).display_name == "B"
    assert User.objects.get(id=a.id).display_name == "mine"


# ------------------------------------------------------------------ DELETE is a documented gap
def test_delete_me_is_not_implemented_and_changes_nothing():
    user, token = make()
    r = call("delete", token)
    assert r.status_code == 405 and r.json()["error"]["code"] == "method_not_allowed"
    row = User.objects.get(id=user.id)
    assert row.status == "active" and row.deleted_at is None


# ------------------------------------------------------------------ audit through the API
def test_audit_event_has_names_only_no_values_or_pii():
    user, token = make()
    secret_name, secret_bio = "رضا-محرمانه", "bio-محرمانه-۱۲۳"
    patch(token, {"first_name": secret_name, "bio": secret_bio, "locale": "en"})
    (e,) = audit_rows()
    assert e.outcome == "success" and e.actor_user_id == e.target_id == user.id
    assert e.target_type == "user"
    assert e.metadata == {"changed_fields": "bio,first_name,locale"}
    with connection.cursor() as cur:
        cur.execute("SELECT row_to_json(t)::text FROM audit_events t")
        dump = " ".join(r[0] for r in cur.fetchall())
    for leaked in (secret_name, secret_bio, PHONE_A, "9121110001"):
        assert leaked not in dump


def test_noop_patch_writes_no_event_and_does_not_touch_updated_at():
    user, token = make(display_name="same")
    before = User.objects.get(id=user.id).updated_at
    r = patch(token, {"display_name": "same"})
    assert r.status_code == 200
    assert not audit_rows() and User.objects.get(id=user.id).updated_at == before


def test_failed_validation_leaves_no_event():
    _, token = make()
    patch(token, {"timezone": "Nope/Nope"})
    assert not audit_rows()


# ------------------------------------------------------------------ OpenAPI
def test_openapi_documents_both_methods_and_no_delete():
    from drf_spectacular.generators import SchemaGenerator

    paths = SchemaGenerator().get_schema(request=None, public=True)["paths"]
    me = paths["/api/v1/me"]
    assert set(me) == {"get", "patch"}
    body = me["patch"]["requestBody"]["content"]["application/json"]["schema"]
    assert body["$ref"].endswith("/PatchedProfileUpdateRequest")
    comp = SchemaGenerator().get_schema(request=None, public=True)["components"]["schemas"]
    assert set(comp["PatchedProfileUpdateRequest"]["properties"]) == {
        "display_name", "first_name", "last_name", "bio", "locale", "timezone",
    }  # fmt: skip
    assert comp["PatchedProfileUpdateRequest"]["properties"]["bio"]["maxLength"] == 1000
    assert {"200", "400", "401", "403"} <= set(me["patch"]["responses"])
    assert {"200", "401", "403"} <= set(me["get"]["responses"])


def _asgi_patch(token, raw: bytes, *, content_length: str | None):
    """PATCH through the ASGI request path; ``content_length=None`` sends a bare stream."""
    from asgiref.sync import async_to_sync
    from django.test import AsyncClient

    class _Client(AsyncClient):
        async def request(self, **scope):
            scope["headers"] = [h for h in scope["headers"] if h[0] != b"content-length"]
            if content_length is not None:
                scope["headers"].append((b"content-length", content_length.encode()))
            return await super().request(**scope)

    return async_to_sync(_Client().patch)(
        URL, raw, content_type="application/json", headers={"Authorization": f"Bearer {token}"}
    )


@pytest.mark.django_db(transaction=True)
def test_oversized_streaming_body_without_content_length_is_413_before_any_parsing(monkeypatch):
    from apps.identity.api import views

    parsed = []
    real = views.ProfileUpdateSerializer.__init__
    monkeypatch.setattr(
        views.ProfileUpdateSerializer,
        "__init__",
        lambda self, *a, **k: (parsed.append(1), real(self, *a, **k))[1],
    )
    user, token = make(display_name="keep")
    big = json.dumps({"bio": "x" * 60_000}).encode()
    r = _asgi_patch(token, big, content_length=None)
    assert r.status_code == 413 and r.json()["error"]["code"] == "payload_too_large"
    assert not parsed  # the serializer was never constructed
    assert User.objects.get(id=user.id).display_name == "keep" and not audit_rows()


@pytest.mark.django_db(transaction=True)
def test_oversized_body_with_understated_content_length_is_413():
    user, token = make(display_name="keep")
    big = json.dumps({"bio": "x" * 60_000}).encode()
    r = _asgi_patch(token, big, content_length="10")
    assert r.status_code == 413
    assert User.objects.get(id=user.id).display_name == "keep" and not audit_rows()


@pytest.mark.django_db(transaction=True)
def test_small_streaming_body_without_content_length_still_works():
    user, token = make()
    r = _asgi_patch(token, json.dumps({"display_name": "stream"}).encode(), content_length=None)
    assert r.status_code == 200, r.content
    assert User.objects.get(id=user.id).display_name == "stream"


# --- production path is Gunicorn/WSGI: no Content-Length / wrong length must fail closed ----------


def test_wsgi_body_without_content_length_is_not_parsed_and_changes_nothing():
    """Django WSGI gives a zero-length stream without CONTENT_LENGTH (this includes chunked)."""
    user, token = make(display_name="keep")
    c = Client()
    r = c.patch(
        URL,
        data=json.dumps({"display_name": "new"}),
        content_type="application/json",
        headers={"Authorization": f"Bearer {token}"},
        CONTENT_LENGTH="",
    )
    assert r.status_code == 400  # empty body: chunked/no-length is unsupported, never parsed
    assert User.objects.get(id=user.id).display_name == "keep" and not audit_rows()


def test_wsgi_oversized_body_without_content_length_is_never_parsed():
    user, token = make(display_name="keep")
    r = Client().patch(
        URL,
        data=json.dumps({"bio": "x" * 60_000}),
        content_type="application/json",
        headers={"Authorization": f"Bearer {token}"},
        CONTENT_LENGTH="",
    )
    assert r.status_code == 400
    assert User.objects.get(id=user.id).display_name == "keep" and not audit_rows()


def test_wsgi_understated_content_length_reads_only_that_many_bytes():
    user, token = make(display_name="keep")
    r = Client().patch(
        URL,
        data=json.dumps({"display_name": "new", "bio": "y" * 60_000}),
        content_type="application/json",
        headers={"Authorization": f"Bearer {token}"},
        CONTENT_LENGTH="20",
    )
    assert r.status_code == 400  # truncated JSON; the rest of the stream is never consumed
    assert User.objects.get(id=user.id).display_name == "keep" and not audit_rows()
