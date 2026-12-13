"""Production settings must refuse to start without real values (no insecure defaults)."""

import os
import subprocess
import sys

import pytest

pytestmark = [pytest.mark.api]


PROD_OK = {
    "DJANGO_SECRET_KEY": "x" * 50,
    "DJANGO_ALLOWED_HOSTS": "example.test",
    "OTP_HMAC_KEY": "k" * 40,
    "JWT_SIGNING_KEY": "j" * 40,
}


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
    env_ok = PROD_OK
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
        PROD_OK,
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


def test_prod_requires_otp_hmac_key():
    env = {k: v for k, v in PROD_OK.items() if k != "OTP_HMAC_KEY"}
    result = _import_prod(env)
    assert result.returncode != 0 and "OTP_HMAC_KEY" in result.stderr


def test_prod_rejects_short_otp_hmac_key():
    result = _import_prod({**PROD_OK, "OTP_HMAC_KEY": "short"})
    assert result.returncode != 0 and "OTP_HMAC_KEY" in result.stderr


@pytest.mark.parametrize("backend", ["fake", "sms", ""])
def test_prod_rejects_any_otp_delivery_backend_other_than_disabled(backend):
    result = _import_prod({**PROD_OK, "OTP_DELIVERY_BACKEND": backend})
    assert result.returncode != 0 and "OTP_DELIVERY_BACKEND" in result.stderr


def test_prod_otp_delivery_is_disabled_and_fake_not_allowed_by_default():
    result = _run_code(
        "import config.settings.prod as s; "
        "assert s.OTP_DELIVERY_BACKEND == 'disabled' and s.OTP_FAKE_DELIVERY_ALLOWED is False",
        PROD_OK,
    )
    assert result.returncode == 0, result.stderr


def test_fake_adapter_refuses_to_run_when_not_allowed():
    result = _run_code(
        "import os; os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings.prod'; "
        "import django; django.setup(); "
        "from apps.identity.services.delivery import FakeOtpDelivery; FakeOtpDelivery()",
        PROD_OK,
    )
    assert result.returncode != 0 and "not allowed" in result.stderr


def test_default_delivery_backend_in_base_settings_is_fail_closed():
    result = _run_code(
        "import config.settings.base as s; "
        "assert s.OTP_DELIVERY_BACKEND == 'disabled' and s.OTP_FAKE_DELIVERY_ALLOWED is False",
    )
    assert result.returncode == 0, result.stderr


def test_prod_requires_jwt_signing_key():
    env = {k: v for k, v in PROD_OK.items() if k != "JWT_SIGNING_KEY"}
    result = _import_prod(env)
    assert result.returncode != 0 and "JWT_SIGNING_KEY" in result.stderr


@pytest.mark.parametrize(
    "key", ["short", "x" * 50, "k" * 40], ids=["short", "same-as-secret-key", "same-as-otp-key"]
)
def test_prod_rejects_weak_or_shared_jwt_signing_key(key):
    result = _import_prod({**PROD_OK, "JWT_SIGNING_KEY": key})
    assert result.returncode != 0 and "JWT_SIGNING_KEY" in result.stderr


def test_prod_rejects_invalid_jwt_key_id():
    result = _import_prod({**PROD_OK, "JWT_KEY_ID": "bad kid!"})
    assert result.returncode != 0 and "JWT_KEY_ID" in result.stderr


@pytest.mark.parametrize("previous", ["old1:short", "k1:" + "p" * 40, "bad kid:" + "p" * 40])
def test_prod_rejects_invalid_previous_jwt_keys(previous):
    result = _import_prod({**PROD_OK, "JWT_PREVIOUS_KEYS": previous})
    assert result.returncode != 0 and "JWT_PREVIOUS_KEYS" in result.stderr


def test_prod_accepts_a_valid_key_rotation_setup():
    ok = {**PROD_OK, "JWT_KEY_ID": "k2", "JWT_PREVIOUS_KEYS": "k1:" + "p" * 40}
    result = _run_code(
        "import config.settings.prod as s; "
        "assert s.JWT_KEY_ID == 'k2' and list(s.JWT_PREVIOUS_KEYS) == ['k1']; "
        "assert s.JWT_ALGORITHM == 'HS256'",
        ok,
    )
    assert result.returncode == 0, result.stderr
