"""DB structure checks against a real PostgreSQL (needs migrations applied)."""

import pytest
from django.db import connection

pytestmark = [pytest.mark.integration, pytest.mark.django_db]


def _scalar(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        row = cursor.fetchone()
    return row[0] if row else None


def test_extensions_enabled():
    with connection.cursor() as cursor:
        cursor.execute("SELECT extname FROM pg_extension")
        names = {row[0] for row in cursor.fetchall()}
    assert {"pgcrypto", "pg_trgm", "btree_gist"} <= names


@pytest.mark.parametrize("table", ["common_idempotency_keys", "common_outbox_events"])
def test_primary_key_is_uuid(table):
    data_type = _scalar(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name = %s AND column_name = 'id'",
        [table],
    )
    assert data_type == "uuid"


def test_indexes_and_constraints_exist():
    wanted = {
        "uq_common_idem_scope_key",
        "ck_common_idem_status",
        "ix_common_idem_expires",
        "ck_common_outbox_status",
        "ix_common_outbox_due",
        "ix_common_outbox_created",
    }
    with connection.cursor() as cursor:
        cursor.execute("SELECT indexname FROM pg_indexes WHERE tablename LIKE 'common_%'")
        names = {row[0] for row in cursor.fetchall()}
        cursor.execute("SELECT conname FROM pg_constraint")
        names |= {row[0] for row in cursor.fetchall()}
    assert wanted <= names


def test_no_currency_column_in_phase01_tables():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name LIKE 'common_%'"
        )
        assert "currency" not in {row[0] for row in cursor.fetchall()}


def test_no_pending_model_changes():
    from django.core.management import call_command

    call_command("makemigrations", "--check", "--dry-run")
