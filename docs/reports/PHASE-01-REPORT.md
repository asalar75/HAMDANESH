# گزارش Phase 01 — وضعیت: در حال انجام / اعتبارسنجی محیط واقعی باقی‌مانده

شاخه: `hamdanesh-phase-01` · تاریخ: 2026-11-20 · **Phase 01 تکمیل‌شده نیست.** PR ساخته نشده است. `main` تغییر نکرده؛ Phase 02 شروع نشده.

> محیط نویسندهٔ کد: بدون Docker daemon، PostgreSQL، Redis و شبکهٔ نصب بسته (Django و سایر وابستگی‌ها نصب نیستند). فقط ruff، mypy و pytest نصب‌شده اجرا شدند. طبق دستور مالک، stub/mock جایگزین اثبات اجرای واقعی نشد.

## 1. فایل‌های ایجادشده/تغییرکرده
- `backend/`: `pyproject.toml`, `manage.py`, `config/{__init__,asgi,wsgi,celery,urls}.py`, `config/settings/{base,dev,test,prod}.py`, `apps/common/{apps,exceptions,middleware,money,request_context,tasks}.py`, `apps/common/models/{base,fields,idempotency,outbox}.py`, `apps/common/services/{idempotency,outbox}.py`, `apps/common/api/{errors,health,idempotent,pagination,permissions,serializers,urls,views}.py`, `apps/common/contracts/__init__.py`, `apps/common/migrations/{0001_extensions,0002_idempotency_outbox}.py`, `.dockerignore`، و `tests/` (unit: 2 فایل؛ integration: 4 فایل؛ api: 5 فایل + `urls.py`).
- `deploy/docker/Dockerfile.backend`, `deploy/compose/compose.dev.yml`, `.env.example`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`.
- مستندات: `README.md`, `NEXT.md`, `CHANGELOG.md`, `docs/{DECISIONS,DATABASE,API,TESTING,DEPLOYMENT}.md`, `docs/qa/PHASE-01-ENV-CHECKLIST.md`, این گزارش.

## 2. نسخه‌ها (`docs/DECISIONS.md` §1.2)
| مورد | وضعیت | منبع |
|---|---|---|
| Python 3.13، Django 5.2 LTS (`~=5.2.19`)، PostgreSQL 17، Redis 8.4 | منبع رسمی دیده شد؛ در انتظار تأیید مالک | endoflife.date (2026-11-19/20) |
| نسخهٔ دقیق DRF، drf-spectacular، Celery، psycopg، redis-py، gunicorn، pytest-django، import-linter، pip-audit، ruff/mypy | **PENDING VERIFICATION** | PyPI (`robots_disallowed`) در دسترس نبود؛ فقط بازهٔ سازگار نوشته شد |
| نسخهٔ Actions (`checkout@v4`, `setup-python@v5`)، gitleaks `8.28.0`، تگ MinIO | **PENDING VERIFICATION** | GitHub API در دسترس نبود |
| lockfile / pin دقیق | **PENDING VERIFICATION** | نیازمند شبکه |

## 3. فرمان‌های واقعاً اجراشده و نتیجه
| بررسی | وضعیت | شاهد |
|---|---|---|
| `ruff check .` (backend) | PASS | `All checks passed!` |
| `ruff format --check .` | PASS | `54 files already formatted` |
| `mypy apps config tests` | PASS | `no issues found in 53 source files` (بدون Django نصب‌شده؛ `ignore_missing_imports`) |
| `pytest -p no:django -m unit tests/unit` | PASS | `22 passed` (money، request-id، لاگ) |
| `python -m compileall` | PASS | بدون خطای نحوی |
| اعتبار YAML (compose، CI، pre-commit) و TOML (pyproject) | PASS | `yaml.safe_load`، `tomllib` |
| بررسی ایستای مرز لایه‌ها (اسکریپت AST خودنوشت) | PASS (محدود) | 0 تخلف؛ **جایگزین `lint-imports` نیست** |
| اسکن الگوی راز (grep) | PASS (محدود) | 0 مورد؛ جایگزین gitleaks نیست |
| وجود `skip`/`xfail` در تست‌ها | PASS | 0 مورد |

## 4. اجرا نشده (NOT RUN)
نصب وابستگی‌ها؛ `import-linter`؛ `pip-audit`؛ `gitleaks`؛ Docker build؛ `docker compose config/up`؛ health واقعی؛ PostgreSQL؛ `makemigrations --check`؛ `migrate` روی دیتابیس خالی و rollback؛ تست‌های integration (همروندی Idempotency، outbox/`SKIP LOCKED`، schema) و API (health، envelope، OpenAPI، pagination، money، `settings.prod`) — **نوشته شده ولی NOT RUN**؛ round-trip Celery↔Redis؛ `spectacular --validate`؛ اجرای CI روی GitHub؛ قطع واقعی Redis/DB.
تست‌های `ready` با monkeypatch قطع را شبیه‌سازی می‌کنند و اثبات قطع واقعی نیستند.

## 5. معیارهای پذیرش دستور اصلی (`docs/prompts/PHASE-01-EXECUTION.md`)
هیچ‌یک از معیارهایی که نیازمند اجرای واقعی‌اند (migration، compose، health، OpenAPI، تست‌های سرویس واقعی، CI) تأیید نشده‌اند → وضعیت کلی: **در حال انجام**.

## 6. ریسک‌های شناخته‌شده (کد بدون اجرا)
migration `0002` دست‌نویس است؛ رفتار `drf-spectacular` روی `TomanField` و نام کامپوننت `ErrorResponse`؛ `CursorPagination`؛ `start_worker` با Redis؛ healthcheck ایمیج MinIO/worker. جزئیات: `docs/qa/PHASE-01-ENV-CHECKLIST.md` §8.

## 7. انحراف از مستندات (ثبت‌شده)
Outbox ستون‌های `status`, `available_at`, `locked_until`, `last_error` و ایندکس جزئی متفاوت دارد (در `docs/DATABASE.md` به‌روز شد). `user_id` در idempotency تا Phase 02 بدون FK است. CORS فعال نشد (کلاینت cross-origin وجود ندارد). تصمیم‌های D-18..D-23 و P-02/03/04/05/12/13 دست‌نخورده‌اند؛ هیچ ماژول دامنه/درگاه/SMS/Push اضافه نشد.

## 8. گام بعد
اجرای `docs/qa/PHASE-01-ENV-CHECKLIST.md` روی رایانهٔ دارای Docker/PostgreSQL/Redis و ثبت نتایج؛ سپس بازبینی مالک و (فقط در صورت موفقیت) PR.
