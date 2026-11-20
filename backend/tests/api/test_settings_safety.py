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


def _run_code(code, extra_env=None):
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("DJANGO_", "DATABASE_", "REDIS_"))
    }
    env.update({"DATABASE_URL": "postgres://u:p@h:5432/d", "REDIS_URL": "redis://h:6379/0"})
    env.update(extra_env or {})
    return subprocess.run(  # noqa: S603
        [sys.executable, "-c", code], env=env, capture_output=True, text=True, check=False
    )


def test_prod_flags_are_safe():
    result = _run_code(
        "import config.settings.prod as s; "
        "assert s.DEBUG is False and s.SECURE_SSL_REDIRECT and s.SECURE_HSTS_SECONDS > 0; "
        "deny = ['apps.common.api.permissions.DenyAll']; "
        "assert s.SPECTACULAR_SETTINGS['SERVE_PERMISSIONS'] == deny",
        {"DJANGO_SECRET_KEY": "x" * 50, "DJANGO_ALLOWED_HOSTS": "example.test"},
    )
    assert result.returncode == 0, result.stderr


def test_importing_config_does_not_select_a_settings_module():
    result = _run_code("import os, config; print(os.environ.get('DJANGO_SETTINGS_MODULE'))")
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "None"


def test_wsgi_without_env_uses_production_settings():
    # No DJANGO_SETTINGS_MODULE and no prod secrets -> must fail asking for the PROD secret key.
    result = _run_code("import config.wsgi")
    assert result.returncode != 0 and "DJANGO_SECRET_KEY" in result.stderr
