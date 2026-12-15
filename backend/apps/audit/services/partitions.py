"""Monthly partitions of ``audit_events`` (the SQL function lives in migration 0001)."""

from __future__ import annotations

import datetime as dt

from django.db import connection
from django.utils import timezone


def partition_name(month: dt.date) -> str:
    return f"audit_events_y{month.year:04d}m{month.month:02d}"


def _add_months(month: dt.date, n: int) -> dt.date:
    idx = month.year * 12 + (month.month - 1) + n
    return dt.date(idx // 12, idx % 12 + 1, 1)


def partition_exists(month: dt.date) -> bool:
    with connection.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", [partition_name(month)])
        return cur.fetchone()[0] is not None


def ensure_partitions(months_ahead: int = 3, *, start: dt.date | None = None) -> list[str]:
    """Create the current month + ``months_ahead`` future partitions if missing. Idempotent.

    Out-of-range timestamps never fail an insert: they land in ``audit_events_default``.
    Rows are never moved or deleted: if the default partition already holds rows for a month,
    creating that month raises (privileged out-of-band maintenance is required).
    """
    if not 0 <= months_ahead <= 24:
        raise ValueError("months_ahead must be within 0..24")
    base = (start or timezone.now().date()).replace(day=1)
    created: list[str] = []
    with connection.cursor() as cur:
        for i in range(months_ahead + 1):
            month = _add_months(base, i)
            existed = partition_exists(month)
            cur.execute("SELECT audit_ensure_partition(%s)", [month])
            if not existed:
                created.append(partition_name(month))
    return created
