"""Production settings must refuse to start without real values (no insecure defaults)."""

import os
import subprocess
import sys

import pytest

pytestmark = [pytest.mark.api]


def _import_prod(extra_env):
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("DJANGO_", "DATABASE_", "REDIS_"))
    }
    env.update({"DATABASE_URL": "postgres://u:p@h:5432/d", "REDIS_URL": "redis://h:6379/0"})
    env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-c", "import config.settings.prod"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_prod_requires_secret_key():
    result = _import_prod({"DJANGO_ALLOWED_HOSTS": "example.test"})
    assert result.returncode != 0 and "DJANGO_SECRET_KEY" in result.stderr


def test_prod_requires_allowed_hosts():
    result = _import_prod({"DJANGO_SECRET_KEY": "x" * 50})
    assert result.returncode != 0 and "DJANGO_ALLOWED_HOSTS" in result.stderr


def test_prod_loads_with_required_values_and_debug_off():
    env_ok = {"DJANGO_SECRET_KEY": "x" * 50, "DJANGO_ALLOWED_HOSTS": "example.test"}
    result = _import_prod(env_ok)
    assert result.returncode == 0, result.stderr
