# گزارش Phase 01 — وضعیت: در حال انجام / اعتبارسنجی محیط واقعی باقی‌مانده

شاخه: `hamdanesh-phase-01` · تاریخ: 2026-11-20 · **Phase 01 تکمیل‌شده نیست.** PR ساخته نشده است. `main` تغییر نکرده؛ Phase 02 شروع نشده.

> محیط نویسندهٔ کد در دور اول: بدون Docker daemon، PostgreSQL، Redis و شبکهٔ نصب بسته (Django و سایر وابستگی‌ها نصب نیستند). فقط ruff، mypy و pytest نصب‌شده اجرا شدند. طبق دستور مالک، stub/mock جایگزین اثبات اجرای واقعی نشد.

## 0. اعتبارسنجی در محیط واقعی (2026-12-11) — علت شکست CI و نتایج
**CI (`ci.yml`) روی GitHub:** سه اجرا روی شاخه، هر سه `failure`.

| Run | Commit | شکست | علت دقیق | وضعیت |
|---|---|---|---|---|
| 44658903077 | `4396020` | `test_swagger_ui_available_in_test_settings` | `TemplateDoesNotExist: drf_spectacular/swagger_ui.html` (`TEMPLATES` تعریف نشده بود) | با افزودن `TEMPLATES` در commit ممیزی رفع شد |
| 44803172877 | `a999f2c` | همان | همان (commit مستندی؛ کد بدون تغییر) | همان |
| 44804333366 | `4f1d79c` | `tests/integration/test_idempotency.py::test_request_that_lost_its_lease_rolls_back_and_does_not_touch_the_new_owner` | `IdempotencyKey.DoesNotExist` — **خطای طراحی تست، نه سرویس** | رفع شد (پایین) |

نتیجهٔ Run 44804333366 (PostgreSQL 17 + Redis 8.4 واقعی): lint ✓، مهاجرت‌ها هم‌خوان با مدل ✓، migrate روی دیتابیس خالی ✓، اعتبار OpenAPI ✓، docker build ✓، security (pip-audit/gitleaks) ✓؛ تست‌ها **109 passed، 1 failed**.

**تحلیل علت:** تست «lease از دست‌رفته» رقابت را با یک `update()` **درون تراکنش handler** شبیه‌سازی می‌کرد. با `LeaseLost` تراکنش handler rollback می‌شود و آن `update` شبیه‌ساز هم برمی‌گردد؛ ردیف دوباره همان deadline اولیه را دارد و پاک‌سازی `owned.delete()` آن را درست (به‌عنوان «هنوز مال من») حذف می‌کند ⇒ `DoesNotExist`. take-over واقعی در اتصال/تراکنش دیگری commit می‌شود و rollback نمی‌شود، پس رفتار سرویس درست است و تست نادرست بود. **اصلاح:** تست `transaction=True` شد و take-over در thread جدا با اتصال مستقل commit می‌شود؛ و ادعای «ردیف مالک جدید دست‌نخورده» با `expires_at == new_deadline` صریح‌تر شد. **این کار برای سبزکردن مصنوعی نبود:** با mutation (حذف شرط `expires_at=deadline` از `owned`) تست جدید FAIL می‌شود و با کد اصلی PASS (هر دو اجرا شد).

**اجرای محلی** (Python 3.13، Django 5.2.20، **PostgreSQL 16.15 و Redis 7.0.15** — نه نسخهٔ پین‌شدهٔ 17/8.4؛ اتکای اصلی بر CI):

| بررسی | نتیجه |
|---|---|
| `pip install ".[dev]"` | PASS (django 5.2.20، celery 5.7.0، drf 3.18.3، drf-spectacular 0.30.0، psycopg 3.3.10، redis 8.2.0) |
| `ruff check .` / `ruff format --check .` / `mypy apps config tests` | PASS / PASS / PASS (56 فایل) |
| `lint-imports` | PASS — 3 contract kept، 0 broken |
| `makemigrations --check --dry-run` | PASS — No changes detected (ریسک migration دست‌نویس رفع شد) |
| `migrate` ← `migrate common zero` ← `migrate` | PASS؛ extensionهای `btree_gist pg_trgm pgcrypto` ساخته شدند؛ ایندکس `uq_common_idem_scope_key … NULLS NOT DISTINCT` تأیید شد |
| `spectacular --validate --fail-on-warn` | PASS (rc=0) |
| `pytest -p no:django -m unit tests/unit` | PASS — 51 passed |
| `pytest` (unit + integration + api، شامل همروندی و round-trip Celery↔Redis) | PASS — **110 passed** پس از اصلاح تست |
| قطع واقعی Redis / PostgreSQL (`runserver` + `curl`) | PASS — `ready` ⇒ 503 با پوشش خطا و بدون افشای اتصال؛ `live` ⇒ 200؛ پس از بازگشت ⇒ 200 |
| `pip-audit --skip-editable` | **محدود:** روی محیط کل sandbox اجرا شد؛ 80 آسیب‌پذیری فقط در بسته‌های غیرمرتبط (pillow، pypdf، oauthlib، httplib2، setuptools، pip، …) و **هیچ‌کدام از وابستگی‌های پروژه**. این اجرا مبنای گیت نیست؛ گیت رسمی = job `security` در CI (PASS) |

**هنوز NOT RUN:** `docker compose up` و healthcheck سرویس‌ها (daemon Docker در دسترس نیست؛ فقط `docker build` در CI PASS شد)؛ `gitleaks` محلی (در CI PASS)؛ قطع/توقف worker هنگام پردازش outbox؛ بازبینی نسخه‌های V-04 با منبع رسمی؛ تولید و commit lockfile؛ ~~اجرای مجدد CI~~ **انجام شد:** Run 48776190571 روی `d065baf` — هر چهار job (lint، test، docker، security) `success`.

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

## 3. یافته‌های ممیزی ایستا (دور 2) و اصلاحات
شدت: Important = رفتار نادرست/ناامن قابل‌اثبات از روی کد؛ Medium؛ Low. **هیچ‌یک از اصلاحات روی Django/PostgreSQL اجرا نشده‌اند**؛ فقط تست‌های pure با اجرای واقعی PASS شده‌اند.

| # | شدت | یافته | اصلاح | شاهد |
|---|---|---|---|---|
| F-01 | Important | `config/celery.py` با `setdefault(DJANGO_SETTINGS_MODULE, dev)` هنگام `import config` پیش از `wsgi/asgi` اجرا می‌شود؛ پس بدون متغیر محیطی، prod به‌جای تنظیمات **prod** با **dev** بالا می‌آمد | حذف setdefault؛ تنظیمات باید از محیط بیاید | تست unit `test_celery_module_must_not_set_a_default_settings_module` اجرا و PASS؛ روی کد قدیمی FAIL می‌شد (بررسی شد). تست‌های subprocess api: NOT RUN |
| F-02 | Important | Idempotency: درخواست کند که lease‌اش منقضی و توسط درخواست دیگر take-over شده بود می‌توانست پاسخ را overwrite کند یا ردیف مالک جدید را حذف کند؛ اثر کسب‌وکار دوباره commit می‌شد | مالکیت با `expires_at` دقیق (CAS) برای take-over، completion و release؛ `LeaseLost` ⇒ rollback تراکنش handler و 409 | تست integration `test_request_that_lost_its_lease_*`: NOT RUN |
| F-03 | Important | Outbox: worker کند پس از take-over lease می‌توانست وضعیت را overwrite کند | به‌روزرسانی‌های نهایی مشروط به `status=processing` و `locked_until` همان claim؛ شمارندهٔ `lost` | تست `test_slow_worker_that_lost_its_lease_*`: NOT RUN |
| F-04 | Medium | هر `LookupError/KeyError` در handler به‌اشتباه `no_handler` گزارش می‌شد | `NoHandlerError` اختصاصی | تست `test_handler_keyerror_*`: NOT RUN |
| F-05 | Medium | کلید completed پس از پایان نگهداری تا purge همچنان replay/422 می‌داد | کلید منقضی حذف و دوباره قابل استفاده است | تست `test_completed_key_past_retention_*`: NOT RUN |
| F-06 | Medium | اثرانگشت درخواست query string را نادیده می‌گرفت و بخش‌ها بدون مرز الحاق می‌شدند | افزودن query + پیشوند طول؛ ماژول pure `fingerprint.py` | 29 تست unit جدید PASS (+ `test_same_key_with_only_a_different_query_string_is_422`: NOT RUN) |
| F-07 | Medium | Swagger UI (drf-spectacular) به `TEMPLATES` نیاز دارد و تعریف نشده بود | `TEMPLATES` + `STATIC_URL` | `test_swagger_ui_available_*`: NOT RUN (رفتار درون drf-spectacular تأیید نشده) |
| F-08 | Medium | HEALTHCHECK ایمیج برای `beat`/`migrate` هم اعمال می‌شد (unhealthy کاذب)؛ و درخواست health با `Host: 127.0.0.1` در prod به `ALLOWED_HOSTS` برمی‌خورد | `healthcheck: disable` برای آن دو؛ HEALTHCHECK هدر Host را از `DJANGO_ALLOWED_HOSTS` می‌گیرد | بررسی ایستای Compose؛ اجرای Docker: NOT RUN |
| F-09 | Low | `redis` جدا از `celery` ممکن بود با محدودیت kombu ناسازگار شود | `celery[redis]` + `redis>=5.2` | PENDING VERIFICATION (نیازمند resolver واقعی) |
| F-10 | Low | `.env.example` متغیرهای اختیاری/prod را مستند نمی‌کرد | افزوده شد | بررسی ایستای اسکریپتی |

نکات تصمیم‌محور (بدون اصلاح خودسرانه): `CsrfViewMiddleware` عمداً نصب نیست و `SECURE_PROXY_SSL_HEADER` به proxy مورد اعتماد وابسته است؛ هر دو در `DEPLOYMENT.md` ثبت شد و با تصمیم احراز هویت (Phase 02) بازبینی شود. `response_body` ذخیره‌شده در DB می‌تواند داده حساس پاسخ را نگه دارد؛ هنگام افزودن endpointهای حساس بازبینی شود.

## 4. فرمان‌های واقعاً اجراشده در این دور و نتیجه
| بررسی | وضعیت | شاهد |
|---|---|---|
| `ruff check .` (backend) | PASS | `All checks passed!` |
| `ruff format --check .` | PASS | `57 files already formatted` |
| `mypy apps config tests` | PASS | `no issues found in 56 source files` (Django نصب نیست؛ `ignore_missing_imports`) |
| `pytest -p no:django -m unit tests/unit` | PASS | `51 passed` (پول، request-id، fingerprint/backoff، invariantهای پیکربندی) |
| تست روی کد قدیمی F-01 | PASS | invariant در کد قدیمی نقض می‌شد (`old celery.py would FAIL: True`) |
| `python -m compileall` | PASS | بدون خطا |
| اعتبار YAML/TOML | PASS | `yaml.safe_load`، `tomllib` |
| سازگاری ایستای Compose (وابستگی‌ها، پورت loopback، volumeها) | PASS (محدود) | اسکریپت؛ جایگزین `docker compose config` نیست |
| متغیرهای Compose/settings در `.env.example` | PASS (محدود) | اسکریپت |
| مرز لایه‌ها (AST خودنوشت) | PASS (محدود) | **جایگزین `lint-imports` نیست** |
| اسکن الگوی راز (grep)، فایل غیر Markdown ناخواسته | PASS (محدود) | 0 مورد؛ جایگزین gitleaks نیست |
| `skip/xfail/mock` در تست‌ها | PASS | 0 مورد (تست‌های `ready` از monkeypatch برای قطع شبیه‌سازی‌شده استفاده می‌کنند و اثبات قطع واقعی نیستند) |

## 4.1 اجرا نشده (NOT RUN)
نصب وابستگی‌ها؛ `import-linter`؛ `pip-audit`؛ `gitleaks`؛ Docker build و compose؛ health واقعی؛ PostgreSQL؛ `makemigrations --check`؛ `migrate` و rollback؛ همهٔ تست‌های integration و api (نوشته شده)؛ round-trip Celery↔Redis؛ `spectacular --validate`؛ اجرای CI؛ قطع واقعی Redis/DB. نسخهٔ دقیق کتابخانه‌ها/Actions/gitleaks/MinIO: PENDING VERIFICATION (§2).

## 5. معیارهای پذیرش دستور اصلی (`docs/prompts/PHASE-01-EXECUTION.md`)
هیچ‌یک از معیارهایی که نیازمند اجرای واقعی‌اند (migration، compose، health، OpenAPI، تست‌های سرویس واقعی، CI) تأیید نشده‌اند → وضعیت کلی: **در حال انجام**.

## 6. ریسک‌های شناخته‌شده (کد بدون اجرا)
migration `0002` دست‌نویس است؛ رفتار `drf-spectacular` روی `TomanField` و نام کامپوننت `ErrorResponse`؛ `CursorPagination`؛ `start_worker` با Redis؛ healthcheck ایمیج MinIO/worker. جزئیات: `docs/qa/PHASE-01-ENV-CHECKLIST.md` §8.

## 7. انحراف از مستندات (ثبت‌شده)
Outbox ستون‌های `status`, `available_at`, `locked_until`, `last_error` و ایندکس جزئی متفاوت دارد (در `docs/DATABASE.md` به‌روز شد). `user_id` در idempotency تا Phase 02 بدون FK است. CORS فعال نشد (کلاینت cross-origin وجود ندارد). تصمیم‌های D-18..D-23 و P-02/03/04/05/12/13 دست‌نخورده‌اند؛ هیچ ماژول دامنه/درگاه/SMS/Push اضافه نشد.

## 8. گام بعد
اجرای `docs/qa/PHASE-01-ENV-CHECKLIST.md` روی رایانهٔ دارای Docker/PostgreSQL/Redis و ثبت نتایج؛ سپس بازبینی مالک و (فقط در صورت موفقیت) PR.
