import pytest


@pytest.fixture
def otp_env(settings):
    """Clean Redis OTP keys + Fake delivery state around a test (test Redis DB only)."""
    import redis

    from apps.identity.services.delivery import FakeOtpDelivery

    client = redis.Redis.from_url(settings.REDIS_URL)

    def wipe():
        for key in client.scan_iter("otp:*"):
            client.delete(key)

    wipe()
    FakeOtpDelivery.reset()
    yield client
    wipe()
    FakeOtpDelivery.reset()
    client.close()


@pytest.fixture(autouse=True)
def _truncate_unmanaged_audit_events(request):
    """``audit_events`` is an unmanaged (raw SQL, partitioned) table, so Django's flush of
    ``transaction=True`` tests does not clear it. Truncate it ourselves after such tests
    (TRUNCATE is not blocked by the row-level immutability trigger)."""
    yield
    marker = request.node.get_closest_marker("django_db")
    transactional = "transactional_db" in request.fixturenames or bool(
        marker and marker.kwargs.get("transaction")
    )
    if transactional:
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("TRUNCATE audit_events")
