# PHASE-01 — فهرست اعتبارسنجی در محیط واقعی

> **وضعیت 2026-12-11:** بندهای 1 (به‌جز lockfile/V-04)، 2، 4، 5 و بخش Redis/DB از بند 6 محلی (PG 16/Redis 7) و در CI (PG 17/Redis 8.4) اجرا شده‌اند؛ نتیجه در `docs/reports/PHASE-01-REPORT.md` §0. هنوز باقی: بند 3 (`docker compose up`/healthcheck)، توقف worker، V-04، lockfile، اجرای مجدد CI. (متن اولیهٔ زیر:) همهٔ موارد زیر در محیط نویسندهٔ کد **NOT RUN** بودند (بدون Docker daemon، PostgreSQL، Redis و شبکهٔ نصب بسته). تا اجرای موفق همه، Phase 01 «تکمیل‌شده» نیست. هر خروجی را با وضعیت PASS/FAIL در `docs/reports/PHASE-01-REPORT.md` ثبت کنید.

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

## 8. مواردی که احتمال خطا دارند (کد بدون اجرا نوشته شده)
- migration `0002` دست‌نویس است (ساخته‌نشده با `makemigrations`).
- `drf-spectacular`: نام کامپوننت `ErrorResponse`، `extend_schema_field` روی `TomanField`، هشدارهای schema.
- `CursorPagination` با `ordering=-created_at` روی مدل‌های واقعی؛ استخراج `next_cursor` از لینک.
- `celery.contrib.testing.worker.start_worker` با Redis واقعی.
- healthcheck `worker` و `mc`/curl در ایمیج MinIO.
