import json
import uuid

import pytest
from django.test import Client, override_settings

from tests.api import urls as test_urls

pytestmark = [pytest.mark.api, pytest.mark.django_db]
URLS = override_settings(ROOT_URLCONF="tests.api.urls")


@pytest.fixture
def client():
    test_urls.CALLS.clear()
    return Client()


def post(client, body, key=None):
    headers = {"Idempotency-Key": key} if key else {}
    return client.post(
        "/api/v1/test/echo", data=json.dumps(body), content_type="application/json", headers=headers
    )


@URLS
def test_missing_key_is_400(client):
    response = post(client, {"price_toman": 100})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "idempotency_key_required"


@URLS
@pytest.mark.parametrize("bad", ["not-a-uuid", str(uuid.uuid1()), "1234"])
def test_non_uuid4_key_is_validation_error(client, bad):
    response = post(client, {"price_toman": 100}, key=bad)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


@URLS
def test_replay_same_response_and_handler_runs_once(client):
    key = str(uuid.uuid4())
    first = post(client, {"price_toman": 150000}, key)
    second = post(client, {"price_toman": 150000}, key)
    assert first.status_code == second.status_code == 201
    assert first.json() == second.json() == {"data": {"price_toman": 150000}}
    assert second["Idempotent-Replayed"] == "true"
    assert "Idempotent-Replayed" not in first
    assert len(test_urls.CALLS) == 1


@URLS
def test_same_key_different_body_is_422(client):
    key = str(uuid.uuid4())
    assert post(client, {"price_toman": 1}, key).status_code == 201
    response = post(client, {"price_toman": 2}, key)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "idempotency_key_reuse"


@URLS
@pytest.mark.parametrize(
    ("value", "code"),
    [
        (1.5, "invalid_amount"),
        ("100", "invalid_amount"),
        (True, "invalid_amount"),
        (-5, "negative_amount"),
        (2**63, "amount_out_of_range"),
    ],
)
def test_money_input_is_strict_integer_toman(client, value, code):
    response = post(client, {"price_toman": value}, str(uuid.uuid4()))
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "price_toman"
    assert error["details"][0]["code"] == code


@URLS
def test_failed_validation_does_not_burn_the_key(client):
    key = str(uuid.uuid4())
    assert post(client, {"price_toman": 1.5}, key).status_code == 400
    assert post(client, {"price_toman": 1500}, key).status_code == 201


def test_money_field_name_must_end_with_toman():
    from rest_framework import serializers

    from apps.common.api.serializers import TomanField

    class Bad(serializers.Serializer):
        price = TomanField()

    with pytest.raises(ValueError, match="_toman"):
        Bad().fields  # noqa: B018 - binding triggers the name check


@URLS
def test_same_key_with_only_a_different_query_string_is_422(client):
    key = str(uuid.uuid4())
    body = json.dumps({"price_toman": 10})
    first = client.post(
        "/api/v1/test/echo?mode=a",
        data=body,
        content_type="application/json",
        headers={"Idempotency-Key": key},
    )
    second = client.post(
        "/api/v1/test/echo?mode=b",
        data=body,
        content_type="application/json",
        headers={"Idempotency-Key": key},
    )
    assert first.status_code == 201
    assert second.status_code == 422
