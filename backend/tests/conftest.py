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
