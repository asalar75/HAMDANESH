"""Static invariants that protect production defaults (cheap, no Django needed)."""

import ast
import pathlib
import re

import pytest

pytestmark = pytest.mark.unit
ROOT = pathlib.Path(__file__).resolve().parents[2]


def _settings_default(path: str) -> str | None:
    """Value of os.environ.setdefault("DJANGO_SETTINGS_MODULE", X) in a module, if present."""
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "setdefault"
            and len(node.args) == 2
            and isinstance(node.args[0], ast.Constant)
            and node.args[0].value == "DJANGO_SETTINGS_MODULE"
        ):
            return ast.literal_eval(node.args[1])
    return None


def test_wsgi_and_asgi_default_to_production_settings():
    assert _settings_default("config/wsgi.py") == "config.settings.prod"
    assert _settings_default("config/asgi.py") == "config.settings.prod"


def test_manage_py_defaults_to_dev_only():
    assert _settings_default("manage.py") == "config.settings.dev"


def test_celery_module_must_not_set_a_default_settings_module():
    # `import config` (package __init__) imports config.celery BEFORE wsgi/asgi run their own
    # setdefault; a default here would silently make dev settings win in production.
    assert _settings_default("config/celery.py") is None
    assert _settings_default("config/__init__.py") is None


def test_base_settings_do_not_enable_debug_or_embed_secrets():
    source = (ROOT / "config/settings/base.py").read_text(encoding="utf-8")
    assert re.search(r"^DEBUG = False", source, re.M)
    assert re.search(r'^SECRET_KEY = ""', source, re.M)
    prod = (ROOT / "config/settings/prod.py").read_text(encoding="utf-8")
    assert "DEBUG = False" in prod and 'env("DJANGO_SECRET_KEY")' in prod  # no default value


def test_no_currency_field_in_phase01_models():
    """D-23: the Phase 01 tables carry no currency column."""
    for path in (ROOT / "apps/common/models").glob("*.py"):
        assert "currency" not in path.read_text(encoding="utf-8").lower(), path.name
