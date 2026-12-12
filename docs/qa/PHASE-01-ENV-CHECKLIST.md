# PHASE-01 — فهرست اعتبارسنجی در محیط واقعی

> **وضعیت 2026-12-12 (پس از مصوبات P-18..P-22):** همهٔ بندها در CI (Run 48946174733 روی `92d1552`: lint، test، docker، security، compose-smoke، همه `success`) اجرا و PASS شده‌اند؛ جدول معیارها در `docs/reports/PHASE-01-REPORT.md` §0. Redis = `redis:8.2.13-alpine`؛ MinIO حذف شده است. بند 3 با `bash deploy/scripts/compose-smoke.sh` و job `compose-smoke`؛ بند 6 در همان اسکریپت؛ «توقف worker» و سقف crash با `tests/integration/test_outbox_recovery.py`.

## 0. پیش‌نیاز
Docker (با Compose v2)، Python 3.13، دسترسی به PyPI و GitHub. `cp .env.example .env`.

## 1. وابستگی‌ها و نسخه‌ها (V-04: حل‌شده با lockfile)
lockfileهای hash‌دار (`backend/requirements/{prod,dev}.lock`، تولید با uv 0.11.32) از قبل commit شده‌اند؛ CI و Docker از همین‌ها نصب می‌کنند. دستورهای فعلی (قدیمی: `pip install ".[dev]"` و `pip freeze` منسوخ‌اند و نباید استفاده شوند):
```bash
cd backend && python -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements/dev.lock && pip check
pip-audit --require-hashes --disable-pip -r requirements/dev.lock
bash requirements/compile.sh [--clean]      # فقط هنگام تغییر وابستگی‌ها؛ uv طبق requirements/uv.txt
```
نسخه‌ها و منابع تأیید: `docs/DECISIONS.md` (V-04، P-20..P-22)؛ MinIO حذف شد (P-19).

## 2. کیفیت ایستا
```bash
ruff check . && ruff format --check . && mypy apps config tests && lint-imports
```
(وضعیت فعلی: هر چهار ابزار در job `lint` CI و محلی اجرا و PASS شده‌اند — Run 48946174733. [تاریخی: در محیط نویسندهٔ اولیه `lint-imports` اجرا نشده بود.])

## 3. Docker و Compose
```bash
docker build -f deploy/docker/Dockerfile.backend -t hamdanesh-backend:local backend
docker compose --env-file .env -f deploy/compose/compose.dev.yml config --quiet
docker compose --env-file .env -f deploy/compose/compose.dev.yml up --build -d
docker compose --env-file .env -f deploy/compose/compose.dev.yml ps          # همه healthy / migrate exited 0
curl -s localhost:8000/api/v1/health/live ; curl -s localhost:8000/api/v1/health/ready
curl -s localhost:8000/api/v1/schema/ | head
```

## 4. دیتابیس و migration
```bash
python manage.py makemigrations --check --dry-run     # migration دست‌نویس باید با مدل‌ها هم‌خوان باشد
python manage.py migrate --noinput                    # روی دیتابیس خالی
python manage.py migrate common zero && python manage.py migrate   # rollback/تکرار (0002 → 0001 → 0002)
```
مواردی که باید بررسی شود: فعال‌بودن `pgcrypto/pg_trgm/btree_gist`، ایندکس‌ها/قیدها، `nulls_distinct=False` (نیازمند PostgreSQL ≥ 15).

## 5. تست‌ها
```bash
pytest -m unit
pytest -m "integration or api"          # شامل همروندی Idempotency/outbox و round-trip Celery↔Redis
python manage.py spectacular --validate --file /tmp/schema.yml
```

## 6. قطع واقعی وابستگی‌ها
```bash
docker compose ... stop redis ; curl -i localhost:8000/api/v1/health/ready   # انتظار 503 بدون افشای اتصال
docker compose ... start redis ; docker compose ... stop db ; curl -i .../ready
```
همچنین: توقف worker هنگام پردازش outbox و بازیابی پس از انقضای اجاره.

## 7. CI و گیت امنیتی
اجرای `ci.yml` روی GitHub (پنج job: lint، test، docker، security، compose-smoke)؛ `gitleaks` با `--redact` و `pip-audit`. تأیید اینکه هیچ راز در لاگ چاپ نمی‌شود.

## 8. ریسک‌های اولیه — وضعیت پس از اجرای واقعی
- migration `0002` دست‌نویس: **رفع** (`makemigrations --check` = No changes detected، CI PG 17.12).
- `drf-spectacular` (`ErrorResponse`، `TomanField`): **رفع** (`spectacular --validate` و `--fail-on-warn` PASS).
- `CursorPagination`، `start_worker` با Redis واقعی: **رفع** (تست‌های api/integration در CI PASS).
- healthcheck `worker`: **رفع** (healthy در compose-smoke)؛ MinIO: **حذف شد** (P-19، مصوب).
- مصوبات P-18..P-22 **اجرا شد** (CI Run 48946174733 روی `92d1552`): سقف crash، حذف MinIO، Redis 8.2.13، pin کامل CI، uv pinشده؛ جزئیات در گزارش و `docs/DECISIONS.md`.
