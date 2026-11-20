"""Test settings. Requires a real PostgreSQL (DATABASE_URL) and Redis (REDIS_URL); no SQLite."""

import os

os.environ.setdefault("DATABASE_URL", "postgres://hamdanesh:hamdanesh@localhost:5432/hamdanesh")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")

from .base import *  # noqa: F403
from .base import env

DEBUG = False
SECRET_KEY = "test-only-not-a-secret"
ALLOWED_HOSTS = ["testserver", "localhost"]
CELERY_RESULT_BACKEND = env("REDIS_URL")
