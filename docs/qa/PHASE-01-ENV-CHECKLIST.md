# PHASE-01 — فهرست اعتبارسنجی در محیط واقعی

> **وضعیت 2026-12-12:** همهٔ بندها در CI (Run 48943646778 روی `cb0070a`) یا محلی اجرا شده‌اند؛ نتایج و وضعیت PASS/FAIL/BLOCKED هر بند در `docs/reports/PHASE-01-REPORT.md` §0. باقی‌مانده: **FAIL** ایمیج MinIO (P-19) و Redis 8.4 EOL (P-20) — تصمیم مالک. بند 3 (compose) با `bash deploy/scripts/compose-smoke.sh` و job `compose-smoke` اجرا می‌شود (MinIO کنار گذاشته شده). بند 6 (قطع Redis/DB) در همان اسکریپت است؛ بند «توقف worker» با `tests/integration/test_outbox_recovery.py`.

## 0. پیش‌نیاز
Docker (با Compose v2)، Python 3.13، دسترسی به PyPI و GitHub. `cp .env.example .env`.

## 1. وابستگی‌ها و نسخه‌ها (حل V-04)
```bash
cd backend && python -m venv .venv && . .venv/bin/activate
pip install ".[dev]" && pip freeze > /tmp/freeze.txt     # سپس lockfile تولید و commit شود
pip-audit --skip-editable
```
نسخه‌های دقیق کتابخانه‌ها، تگ‌های Actions/MinIO/gitleaks را با منبع رسمی تأیید و در `docs/DECISIONS.md` (V-04) ثبت کنید.

## 2. کیفیت ایستا
```bash
ruff check . && ruff format --check . && mypy apps config tests && lint-imports
```
(پیش‌تر: ruff و mypy بدون Django نصب‌شده اجرا و PASS شد؛ `lint-imports` اجرا نشد.)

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
اجرای `ci.yml` روی GitHub (چهار job)؛ `gitleaks` با `--redact` و `pip-audit`. تأیید اینکه هیچ راز در لاگ چاپ نمی‌شود.

## 8. ریسک‌های اولیه — وضعیت پس از اجرای واقعی
- migration `0002` دست‌نویس: **رفع** (`makemigrations --check` = No changes detected، CI PG 17.12).
- `drf-spectacular` (`ErrorResponse`، `TomanField`): **رفع** (`spectacular --validate` و `--fail-on-warn` PASS).
- `CursorPagination`، `start_worker` با Redis واقعی: **رفع** (تست‌های api/integration در CI PASS).
- healthcheck `worker`: **رفع** (healthy در compose-smoke)؛ healthcheck/ایمیج MinIO: **باز** (P-19).
- باز: P-18 (پیام سمی)، P-20 (Redis EOL)، P-21 (Actions/gitleaks).
