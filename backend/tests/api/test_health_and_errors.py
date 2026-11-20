import uuid

import pytest
from django.test import Client, override_settings

from apps.common.api import health

pytestmark = [pytest.mark.api, pytest.mark.django_db]
URLS = override_settings(ROOT_URLCONF="tests.api.urls")


@pytest.fixture
def client():
    return Client(raise_request_exception=False)


@URLS
def test_live_is_ok_and_has_request_id(client):
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok"}}
    assert uuid.UUID(response["X-Request-ID"]).version == 4


@URLS
def test_valid_incoming_request_id_is_echoed_and_invalid_replaced(client):
    assert (
        client.get("/api/v1/health/live", headers={"X-Request-ID": "abc-12345678"})["X-Request-ID"]
        == "abc-12345678"
    )
    replaced = client.get("/api/v1/health/live", headers={"X-Request-ID": "bad id!"})
    assert replaced["X-Request-ID"] != "bad id!"


@URLS
def test_ready_ok_with_real_dependencies(client):
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ready"}}


@URLS
@pytest.mark.parametrize("down", ["check_database", "check_redis"])
def test_ready_returns_503_without_leaking_internals(client, monkeypatch, down):
    # NOTE: simulated outage (monkeypatch). A real stop-the-service test runs in compose.
    monkeypatch.setattr(health, down, lambda: False)
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    body = response.json()["error"]
    assert body["code"] == "service_unavailable"
    assert body["request_id"] == response["X-Request-ID"]
    text = response.content.decode()
    assert "postgres://" not in text and "redis://" not in text


@URLS
def test_not_found_uses_error_envelope(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    assert set(response.json()["error"]) == {"code", "message", "details", "request_id"}
    assert response.json()["error"]["code"] == "not_found"


@URLS
def test_method_not_allowed_envelope(client):
    response = client.post("/api/v1/health/live")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


@URLS
def test_unhandled_exception_gives_500_envelope_without_details(client):
    response = client.get("/api/v1/test/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret internal detail" not in response.content.decode()


@URLS
def test_views_without_explicit_permissions_are_denied(client):
    response = client.get("/api/v1/test/denied")
    assert response.status_code in (401, 403)
    assert response.json()["error"]["code"] in {"permission_denied", "unauthenticated"}
