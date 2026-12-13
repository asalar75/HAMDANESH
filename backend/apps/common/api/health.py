"""Health checks. Ready probes real dependencies but never exposes connection details."""

import logging

import redis
from django.conf import settings
from django.db import connection

logger = logging.getLogger(__name__)


def check_database() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
        return True
    except Exception as exc:
        logger.warning("readiness: database check failed (%s)", type(exc).__name__)
        return False


def check_redis() -> bool:
    try:
        client = redis.Redis.from_url(
            settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2
        )
        try:
            return bool(client.ping())
        finally:
            client.close()
    except Exception as exc:
        logger.warning("readiness: redis check failed (%s)", type(exc).__name__)
        return False


def run_checks() -> dict[str, bool]:
    return {"database": check_database(), "redis": check_redis()}
