import json

import pytest
from django.test import Client, override_settings

pytestmark = [pytest.mark.api, pytest.mark.django_db]


@override_settings(ROOT_URLCONF="tests.api.urls")
def test_schema_is_valid_and_documents_contract():
    response = Client().get("/api/v1/schema/", headers={"Accept": "application/json"})
    assert response.status_code == 200
    schema = json.loads(response.content)
    assert schema["openapi"].startswith("3.")
    assert {"/api/v1/health/live", "/api/v1/health/ready"} <= set(schema["paths"])
    assert "تومان" in schema["info"]["description"]
    ready = schema["paths"]["/api/v1/health/ready"]["get"]["responses"]
    assert {"200", "503"} <= set(ready)
    assert "ErrorResponse" in schema["components"]["schemas"]
    assert "currency" not in json.dumps(schema)  # D-23: no currency field in the MVP API


@override_settings(ROOT_URLCONF="tests.api.urls")
def test_swagger_ui_available_in_test_settings():
    assert Client().get("/api/v1/docs/").status_code == 200
