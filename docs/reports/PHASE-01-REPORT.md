# گزارش Phase 01 — وضعیت کلی: **IN PROGRESS (COMPLETE نیست)**

شاخه: `hamdanesh-phase-01` · تاریخ: 2026-12-12 · PR ساخته نشده؛ `main` تغییر نکرده؛ Phase 02 شروع نشده.
**SHA کد (CI روی آن اجرا شده):** `cb0070ae2cbd430d207d9bd14fd527b046437a0d` — CI Run [48943646778](https://github.com/asalar75/HAMDANESH/actions/runs/48943646778): هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`.
**SHA مستندات:** کامیت بعدی (`git log`)؛ فقط مستندات + دو توضیح comment در `ci.yml` و `compose.dev.yml`؛ هیچ خط اجرایی کد تغییر نکرد. CI آن کامیت جداگانه در انتهای کار بررسی و در گزارش نهایی چت اعلام می‌شود. (هر کامیت مستندی CI را دوباره اجرا می‌کند؛ نتیجهٔ آن‌ها بخشی از این شواهد نیست.)

**چرا COMPLETE نیست:** دو معیار اجباری FAIL هستند و هر دو تصمیم مالک می‌خواهند (جدول §0): ایمیج MinIO پین‌شده قابل pull نیست؛ Redis 8.4 به EOL رسیده است.

## 0. معیارها (PASS / FAIL / BLOCKED / NOT RUN)
| # | معیار | وضعیت | شاهد (محیط، نسخه) |
|---|---|---|---|
| 1 | Ruff، format، mypy، import-linter | PASS | job `lint` Run 48943646778 (Python 3.13.18)؛ محلی: `All checks passed`، mypy `no issues in 58 files` (mypy 2.4.1 از lock)، `3 kept, 0 broken` |
| 2 | نصب تمیز از lockfile | PASS | venv تازه: `pip install --require-hashes -r requirements/dev.lock` + `pip check` = No broken requirements؛ CI (lint/test/security) و `docker build` از lock نصب می‌کنند. lockfile: `uv pip compile --generate-hashes` (uv 0.11.32؛ فقط ابزار توسعه؛ P-22) |
| 3 | `makemigrations --check`، migrate روی DB خالی، rollback، migrate مجدد | PASS | job `test` روی PostgreSQL **17.12**: `No changes detected`؛ `Applying 0001/0002`؛ `Unapplying 0002/0001`؛ `Applying 0001/0002` |
| 4 | تست‌های unit/integration/api با PostgreSQL و Redis واقعی | PASS | CI: **113 passed** (PostgreSQL 17.12، `redis:8.4-alpine`) |
| 5 | اعتبار OpenAPI | PASS | CI `spectacular --validate`؛ محلی با `--fail-on-warn` rc=0 |
| 6 | Docker build | PASS | job `docker` و build چهار ایمیج در `compose-smoke` (Docker 29.4.2، Compose v5.1.3، ubuntu runner) |
| 7 | Compose config/up، healthها، endpointها (بدون MinIO) | PASS | `compose-smoke`: migrate exit 0؛ db/redis/backend/worker `running healthy restarts=0`؛ beat `running` (بدون healthcheck)؛ `/health/live` و `/health/ready` ⇒ 200 `{"data":...}`؛ schema = `openapi: 3.0.3`؛ لاگ بدون traceback و بدون مقدار راز؛ `down` بدون حذف volume (`pgdata` باقی ماند) |
| 7b | راه‌اندازی سرویس MinIO | **FAIL** | `pull access denied for minio/minio, repository does not exist` (Run 48942861153). اثر: object storage در Compose بالا نمی‌آید؛ هیچ کد Phase 01 به آن وابسته نیست. اقدام: تصمیم مالک P-19. در smoke عمداً کنار گذاشته شده |
| 8 | قطع و بازیابی واقعی Redis/DB | PASS | `compose-smoke`: با توقف redis و db: `ready=503`، `live=200`، بدنه بدون `redis://`/`postgres://`/password؛ پس از start: `ready=200`. محلی (PG 16/Redis 7) هم PASS |
| 9 | Outbox: termination/recovery | PASS | 3 تست worker-واقعی (SIGKILL، lease، reclaim، worker قدیمی) در CI؛ **mutation-verified** محلی (PG 16.15/Redis 7.0.15): حذف ownership guard ⇒ 2 تست FAIL؛ حذف reclaim ⇒ 3 FAIL |
| 10 | pip-audit و gitleaks در CI | PASS | job `security`: `pip-audit --require-hashes --disable-pip -r requirements/dev.lock` (فقط وابستگی‌های قفل‌شدهٔ پروژه؛ همان فرمان محلی: `No known vulnerabilities found`)؛ gitleaks 8.28.0 با `--redact --exit-code 1` |
| 11 | همهٔ jobهای CI روی آخرین commit کد | PASS | 5/5 روی `cb0070a` |
| 12 | نسخهٔ پشتیبانی‌شدهٔ اجزا (V-01..V-04) | **FAIL** | Python 3.13.18 (EOL 2029-10-31)، Django 5.2.20 LTS (2028-04-30)، PostgreSQL 17.12 (2029-11-08) پشتیبانی‌شده‌اند؛ **Redis 8.4 در 2026-08-10 EOL** شده (P-20)؛ Actions/gitleaks یک نسخهٔ major/minor عقب‌اند (کار می‌کنند؛ P-21)؛ MinIO: ردیف 7b |
| — | `docker compose up` **محلی در sandbox** | BLOCKED | daemon بالا آمد ولی `registry-1.docker.io` توسط سیاست شبکهٔ sandbox رد شد (HTTP 403)؛ شاهد معادل از CI آمده است |
| — | gitleaks محلی | NOT RUN | فقط در CI (PASS) |

## 1. تاریخچهٔ CI و علت شکست‌ها
| Run | Commit | نتیجه | علت و اصلاح |
|---|---|---|---|
| 44658903077 / 44803172877 | `4396020` / `a999f2c` | failure | `TemplateDoesNotExist: drf_spectacular/swagger_ui.html` ⇒ `TEMPLATES` اضافه شد (F-07) |
| 44804333366 | `4f1d79c` | failure (109 passed، 1 failed) | **خطای طراحی تست:** شبیه‌سازی take-over درون تراکنش handler با `LeaseLost` rollback می‌شد. اصلاح: thread با اتصال مستقل + `transaction=True`؛ mutation-verified (commit `d065baf`) |
| 48776190571 | `d065baf` | success | — |
| 48942861153 | `a0a5cf5` | failure (compose-smoke) | MinIO قابل pull نیست (7b) |
| 48943125739 | `ad7b600` | failure (compose-smoke) | **باگ واقعی:** `celery beat` با `PermissionError: celerybeat-schedule` بالا نمی‌آمد (`/app` برای کاربر غیر root قابل‌نوشتن نیست) ⇒ `--schedule=/tmp/celerybeat-schedule` (F-11) |
| 48943365486 | `1647809` | success | — |
| 48943646778 | `cb0070a` | success | rollback مهاجرت و outage/recovery اضافه شد؛ **SHA کد نهایی** |

## 2. یافته‌های بیشتر (دور اعتبارسنجی محیط)
| # | شدت | یافته | وضعیت |
|---|---|---|---|
| F-11 | Important | beat در Compose کرش می‌کرد (بالا) | رفع‌شده؛ شاهد: `compose-smoke` |
| F-12 | Medium | mypy 2.4.1 (از lock) دو خطای typing در تست جدید داد (`proc.stdout` اختیاری) | رفع‌شده با assert صریح |
| F-13 | Important | ایمیج MinIO پین‌شده pull نمی‌شود | **باز** — P-19 |
| F-14 | Important | Redis 8.4 EOL | **باز** — P-20 |
| F-15 | Medium | **پیام سمی:** `_claim` پس از crash هر بار `attempts` را زیاد می‌کند ولی سقفی نیست؛ فقط خطای handler به `failed` می‌رسد. قرارداد تعریف‌نشده است | **باز** — P-18 (بدون ابداع semantics؛ تست خاصی ننوشتم) |
| F-16 | Low | Actions و gitleaks عقب‌اند (هشدار Node 20) | باز — P-21 |

## 3. یافته‌های ممیزی ایستا (دور قبل) — تاریخی
شدت: Important = رفتار نادرست/ناامن قابل‌اثبات از روی کد؛ Medium؛ Low. ستون «شاهد» در دور اول نوشته شد؛ **وضعیت به‌روز (2026-12-12): همهٔ تست‌های integration/api نام‌برده در CI Run 48943646778 روی PostgreSQL 17.12 و Redis 8.4 اجرا و PASS شدند** (113 passed)؛ عبارت «NOT RUN» در این ستون تاریخی است.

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

## 4. نسخه‌ها و منابع (`docs/DECISIONS.md` §1.2، بررسی 2026-12-12)
| مورد | نسخه/یافته | منبع |
|---|---|---|
| Python | 3.13.18 (2026-10-25)، EOL 2029-10-31 | endoflife.date (نسخهٔ ذخیره‌شده) |
| Django | 5.2.20 (2026-12-02) LTS، EOL 2028-04-30 | endoflife.date + lock |
| PostgreSQL | 17.12، EOL 2029-11-08 (CI: 17.12) | endoflife.date؛ لاگ CI |
| Redis | 8.4 EOL 2026-08-10؛ 8.10/8.12 فعال | endoflife.date |
| DRF 3.18.3، drf-spectacular 0.30.0، Celery 5.7.0، redis-py 8.2.0، psycopg 3.3.10، gunicorn 23.0.0، pytest 9.2.0، ruff 0.17.7، mypy 2.4.1، import-linter 2.17، pip-audit 2.10.1 | قفل‌شده با hash | `backend/requirements/*.lock` (PyPI) |
| `actions/checkout` / `setup-python` | آخرین v7.0.1 / v7.1.0؛ پروژه v4/v5 | صفحهٔ release GitHub (نسخهٔ ذخیره‌شده؛ بدون سال در متن صفحه) |
| gitleaks | آخرین v8.30.1؛ پروژه 8.28.0 | همان |
| MinIO | آخرین تگ سورس `RELEASE.2025-10-15T17-29-55Z`؛ ایمیج پین‌شده pull نمی‌شود | صفحهٔ release؛ CI Run 48942861153 |

محدودیت: GitHub API برای مخزن‌های ثالث در این sandbox مسدود بود؛ صفحات release/endoflife نسخهٔ ذخیره‌شده با تاریخ بازیابی بودند. این‌ها «تأیید نسخه» برای تصمیم مالک‌اند، نه تصمیم جدید.

## 5. فایل‌های ایجادشده/تغییرکرده
- `backend/`: `pyproject.toml`, `manage.py`, `config/{__init__,asgi,wsgi,celery,urls}.py`, `config/settings/{base,dev,test,prod}.py`, `apps/common/{apps,exceptions,middleware,money,request_context,tasks}.py`, `apps/common/models/{base,fields,idempotency,outbox}.py`, `apps/common/services/{idempotency,outbox}.py`, `apps/common/api/{errors,health,idempotent,pagination,permissions,serializers,urls,views}.py`, `apps/common/contracts/__init__.py`, `apps/common/migrations/{0001_extensions,0002_idempotency_outbox}.py`, `.dockerignore`، و `tests/` (unit: 2 فایل؛ integration: 4 فایل؛ api: 5 فایل + `urls.py`).
- `deploy/docker/Dockerfile.backend`, `deploy/compose/compose.dev.yml`, `.env.example`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`.
- مستندات: `README.md`, `NEXT.md`, `CHANGELOG.md`, `docs/{DECISIONS,DATABASE,API,TESTING,DEPLOYMENT}.md`, `docs/qa/PHASE-01-ENV-CHECKLIST.md`, این گزارش.
- **افزوده‌شده در دور اعتبارسنجی محیط (2026-12-12):** `backend/requirements/{prod,dev}.lock`, `backend/tests/integration/{test_outbox_recovery,outbox_worker_process}.py`, `deploy/scripts/compose-smoke.sh`؛ تغییر: `.github/workflows/ci.yml`, `deploy/docker/Dockerfile.backend`, `deploy/compose/compose.dev.yml` (beat)، `backend/pyproject.toml` (توضیح)، `docs/{DECISIONS,TESTING,DEPLOYMENT}.md`, `NEXT.md`, `CHANGELOG.md`, `docs/qa/PHASE-01-ENV-CHECKLIST.md`, این گزارش.

## 6. انحراف از مستندات (ثبت‌شده)
Outbox ستون‌های `status`, `available_at`, `locked_until`, `last_error` و ایندکس جزئی متفاوت دارد (در `docs/DATABASE.md` به‌روز شد). `user_id` در idempotency تا Phase 02 بدون FK است. CORS فعال نشد (کلاینت cross-origin وجود ندارد). تصمیم‌های D-18..D-23 و P-02/03/04/05/12/13 دست‌نخورده‌اند؛ هیچ ماژول دامنه/درگاه/SMS/Push اضافه نشد.

## 7. گام بعد (اقدام مالک)
1. تصمیم دربارهٔ P-19 (MinIO) و P-20 (Redis) — تا آن زمان Phase 01 COMPLETE اعلام نمی‌شود. 2. تصمیم دربارهٔ P-18 (پیام سمی)، P-21، P-22. 3. پس از بستن FAILها: بازبینی مالک و فقط با دستور صریح او PR.
