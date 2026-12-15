"""Shared settings. Everything sensitive comes from the environment.

Dev/test may provide obviously fake defaults; prod (see prod.py) requires real values.
"""

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        from django.core.exceptions import ImproperlyConfigured

        raise ImproperlyConfigured(f"Environment variable {name} is required.")
    return value


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


def parse_database_url(url: str) -> dict[str, object]:
    """Parse postgres://user:pass@host:port/dbname (PostgreSQL only; no SQLite fallback)."""
    parsed = urlparse(url)
    if parsed.scheme not in {"postgres", "postgresql"}:
        from django.core.exceptions import ImproperlyConfigured

        raise ImproperlyConfigured("DATABASE_URL must be a postgres:// URL (PostgreSQL only).")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parsed.path.lstrip("/"),
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port or 5432),
        "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
    }


DEBUG = False  # overridden explicitly in dev/test only
SECRET_KEY = ""  # set per environment
ALLOWED_HOSTS: list[str] = []

INSTALLED_APPS = [
    "django.contrib.postgres",
    "rest_framework",
    "drf_spectacular",
    "apps.common",
    "apps.identity",
    "apps.rbac",
    "apps.audit",
]

MIDDLEWARE = [
    "apps.common.middleware.RequestIDMiddleware",  # first: every response/log has a request id
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {"default": parse_database_url(env("DATABASE_URL"))}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"  # unused: all PKs are explicit UUIDv4

# Needed only by the Swagger UI page of drf-spectacular (dev/test); no project templates exist.
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]
STATIC_URL = "/static/"

LANGUAGE_CODE = "fa"
TIME_ZONE = "UTC"  # DB and API are UTC; Jalali display happens in clients
USE_TZ = True
USE_I18N = True

REDIS_URL = env("REDIS_URL")

# --- DRF -----------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,  # django.contrib.auth is not installed until Phase 02
    # Secure by default: every view must declare its permissions explicitly.
    "DEFAULT_PERMISSION_CLASSES": ["apps.common.api.permissions.DenyAll"],
    "EXCEPTION_HANDLER": "apps.common.api.errors.exception_handler",
    "DEFAULT_PAGINATION_CLASS": "apps.common.api.pagination.CursorEnvelopePagination",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [],
}

SPECTACULAR_SETTINGS = {
    "TITLE": "HamDanesh API",
    "DESCRIPTION": (
        "API هم‌دانش. همهٔ مبالغ عدد صحیح به **تومان** هستند و نام هر فیلد مبلغ پسوند "
        "`_toman` دارد (D-19)."
    ),
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],  # prod overrides
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "COMPONENT_SPLIT_REQUEST": True,
}

# --- Idempotency / outbox ---------------------------------------------------
IDEMPOTENCY_TTL_SECONDS = int(os.environ.get("IDEMPOTENCY_TTL_SECONDS", "86400"))  # >= 24h
IDEMPOTENCY_LEASE_SECONDS = int(os.environ.get("IDEMPOTENCY_LEASE_SECONDS", "300"))
OUTBOX_BATCH_SIZE = int(os.environ.get("OUTBOX_BATCH_SIZE", "100"))
OUTBOX_MAX_ATTEMPTS = int(os.environ.get("OUTBOX_MAX_ATTEMPTS", "8"))
OUTBOX_LEASE_SECONDS = int(os.environ.get("OUTBOX_LEASE_SECONDS", "120"))
OUTBOX_BACKOFF_BASE_SECONDS = int(os.environ.get("OUTBOX_BACKOFF_BASE_SECONDS", "5"))

# --- Identity / OTP (Phase 02, M2.2) ----------------------------------------------
# Values from docs/SECURITY.md §2 and docs/API.md §9.1: 6 digits, 2 min TTL, 5 attempts,
# 60 s resend.
OTP_TTL_SECONDS = 120
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_AFTER_SECONDS = 60
# Rate-limit numbers below are NOT owner decisions (the docs give none): conservative
# implementation defaults, tunable by environment, to be confirmed in the Phase 02 report.
OTP_RATE_PHONE_PER_DAY = int(os.environ.get("OTP_RATE_PHONE_PER_DAY", "10"))
OTP_RATE_IP_PER_HOUR = int(os.environ.get("OTP_RATE_IP_PER_HOUR", "30"))
OTP_LOCK_BASE_SECONDS = int(os.environ.get("OTP_LOCK_BASE_SECONDS", "300"))  # doubles per lock
OTP_LOCK_MAX_SECONDS = int(os.environ.get("OTP_LOCK_MAX_SECONDS", "86400"))
# Fail-closed delivery (OQ-SMS is open): "disabled" refuses to send; "fake" is dev/test only and
# additionally needs OTP_FAKE_DELIVERY_ALLOWED (True only in dev/test settings).
OTP_DELIVERY_BACKEND = os.environ.get("OTP_DELIVERY_BACKEND", "disabled")
OTP_FAKE_DELIVERY_ALLOWED = False
OTP_HMAC_KEY = ""  # set per environment (dev/test: fake value; prod: required, >= 32 chars)

# --- Sessions / tokens (Phase 02, M2.3; P-06) -------------------------------------
# Access token: short-lived JWT (15 min target per API.md/SECURITY.md). Refresh token: opaque.
JWT_ALGORITHM = "HS256"  # explicit allowlist of exactly one algorithm; never read from tokens
JWT_ISSUER = "hamdanesh"
JWT_AUDIENCE = "hamdanesh-api"
ACCESS_TOKEN_TTL_SECONDS = int(os.environ.get("ACCESS_TOKEN_TTL_SECONDS", "900"))
# NOT an owner decision (the docs give no refresh lifetime): implementation default, absolute
# session lifetime (rotation does not extend it); to be confirmed by the owner.
REFRESH_TOKEN_TTL_SECONDS = int(os.environ.get("REFRESH_TOKEN_TTL_SECONDS", str(30 * 86400)))
JWT_KEY_ID = os.environ.get("JWT_KEY_ID", "k1")
JWT_SIGNING_KEY = ""  # dedicated key, independent of SECRET_KEY (dev/test: fake; prod: required)
# Verify-only previous keys for rotation: "kid:key,kid2:key2" (env JWT_PREVIOUS_KEYS).
JWT_PREVIOUS_KEYS: dict[str, str] = dict(
    item.split(":", 1) for item in env_list("JWT_PREVIOUS_KEYS") if ":" in item
)

# --- Celery (P-04) ----------------------------------------------------------
CELERY_BROKER_URL = REDIS_URL
CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TIMEZONE = "UTC"
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BEAT_SCHEDULE = {
    "common-process-outbox": {"task": "common.process_outbox", "schedule": 30.0},
}

# --- Logging ------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {"request_id": {"()": "apps.common.request_context.RequestIDFilter"}},
    "formatters": {
        "plain": {"format": "%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s"}
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "plain",
            "filters": ["request_id"],
        }
    },
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}

# No object-storage setting in Phase 01 (P-19); the S3-compatible contract is a later phase.
