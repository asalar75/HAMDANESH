"""Production. Every sensitive value is REQUIRED from the environment; no insecure defaults."""

from .base import *  # noqa: F403
from .base import env, env_list

DEBUG = False
SECRET_KEY = env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS is required in production.")

SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/"]  # orchestrator probes arrive over plain HTTP
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

# No authentication exists yet (Phase 02): do not publish the schema/docs in production.
SPECTACULAR_SETTINGS = {
    **SPECTACULAR_SETTINGS,  # noqa: F405
    "SERVE_PERMISSIONS": ["apps.common.api.permissions.DenyAll"],
}

# OTP: the HMAC key is required; delivery stays disabled (fail-closed) until the owner decides
# OQ-SMS and a real adapter exists. "fake" is rejected outright in production.
OTP_HMAC_KEY = env("OTP_HMAC_KEY")
if len(OTP_HMAC_KEY) < 32:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("OTP_HMAC_KEY must be at least 32 characters in production.")
OTP_DELIVERY_BACKEND = env("OTP_DELIVERY_BACKEND", "disabled")
if OTP_DELIVERY_BACKEND != "disabled":
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "OTP_DELIVERY_BACKEND must be 'disabled' in production until OQ-SMS is decided."
    )
OTP_FAKE_DELIVERY_ALLOWED = False

# JWT signing key (P-06): dedicated, strong, distinct from the other secrets; fail-closed.
import re as _re  # noqa: E402

from django.core.exceptions import ImproperlyConfigured as _Improper  # noqa: E402

JWT_SIGNING_KEY = env("JWT_SIGNING_KEY")
if len(JWT_SIGNING_KEY) < 32:
    raise _Improper("JWT_SIGNING_KEY must be at least 32 characters in production.")
if JWT_SIGNING_KEY in {SECRET_KEY, OTP_HMAC_KEY}:
    raise _Improper("JWT_SIGNING_KEY must differ from DJANGO_SECRET_KEY and OTP_HMAC_KEY.")
if not _re.fullmatch(r"[A-Za-z0-9_-]{1,32}", JWT_KEY_ID):  # noqa: F405
    raise _Improper("JWT_KEY_ID must match [A-Za-z0-9_-]{1,32}.")
for _kid, _key in JWT_PREVIOUS_KEYS.items():  # noqa: F405
    if len(_key) < 32 or not _re.fullmatch(r"[A-Za-z0-9_-]{1,32}", _kid) or _kid == JWT_KEY_ID:  # noqa: F405
        raise _Improper("JWT_PREVIOUS_KEYS entries need a distinct valid kid and a >=32-char key.")
