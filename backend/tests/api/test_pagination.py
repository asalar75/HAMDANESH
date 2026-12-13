import uuid

import pytest
from django.test import Client, override_settings

from apps.common.models import OutboxEvent

pytestmark = [pytest.mark.api, pytest.mark.django_db]


@override_settings(ROOT_URLCONF="tests.api.urls")
def test_cursor_pagination_envelope():
    for _ in range(5):
        OutboxEvent.objects.create(
            aggregate_type="t", aggregate_id=uuid.uuid4(), event_type="e", payload={}
        )
    client = Client()
    page1 = client.get("/api/v1/test/events?limit=2").json()
    assert page1["meta"]["has_more"] is True and page1["meta"]["limit"] == 2
    assert len(page1["data"]) == 2
    seen = {item["id"] for item in page1["data"]}
    cursor = page1["meta"]["next_cursor"]
    while cursor:
        page = client.get(f"/api/v1/test/events?limit=2&cursor={cursor}").json()
        seen |= {item["id"] for item in page["data"]}
        cursor = page["meta"]["next_cursor"]
    assert len(seen) == 5
    last = client.get("/api/v1/test/events?limit=50").json()
    assert last["meta"] == {"next_cursor": None, "has_more": False, "limit": 50}


@override_settings(ROOT_URLCONF="tests.api.urls")
def test_limit_is_capped():
    assert Client().get("/api/v1/test/events?limit=9999").json()["meta"]["limit"] == 50
