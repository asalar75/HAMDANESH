"""Local development only. Fake credentials; never use in any shared environment."""

from .base import *  # noqa: F403
from .base import env, env_bool, env_list

DEBUG = env_bool("DJANGO_DEBUG", True)
SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-not-a-secret")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
OTP_HMAC_KEY = env("OTP_HMAC_KEY", "dev-only-otp-hmac-key-not-a-secret-0123456789")
OTP_DELIVERY_BACKEND = env("OTP_DELIVERY_BACKEND", "fake")
OTP_FAKE_DELIVERY_ALLOWED = True  # dev only; the fake never logs or returns the code
JWT_SIGNING_KEY = env("JWT_SIGNING_KEY", "dev-only-jwt-signing-key-not-a-secret-0123456789")
