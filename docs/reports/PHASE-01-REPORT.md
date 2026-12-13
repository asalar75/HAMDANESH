# گزارش Phase 01 — وضعیت: **COMPLETE (تأیید صریح مالک 2026-12-13) و ادغام‌شده در `main` (PR #2، Squash، `a1a8980`)**؛ همهٔ معیارهای اجباری PASS

شاخه: `hamdanesh-phase-01` · تاریخ: 2026-12-12 (اعلام COMPLETE: 2026-12-13) · **وضعیت جاری (به‌روزرسانی پس از ادغام):** PR #2 با Squash در `main` ادغام شد (2026-12-13T07:52:29Z، commit `a1a89805f3e0ca2892805ac9d5fce9f888bf55c5`؛ CI push روی آن Run 49084063697 `success`، مربوط به commit ادغام نه اعتبارسنجی کد)؛ Phase 02 شروع نشده. (متن این گزارش در سایر بخش‌ها وضعیت و شواهد تاریخی قبل از ادغام است.)
**SHA کد (CI روی آن اجرا شده):** `92d15520d846bd5e13ae4aa14df9b35516e2861a` — CI Run [48946174733](https://github.com/asalar75/HAMDANESH/actions/runs/48946174733): `lint`، `test`، `docker`، `security`، `compose-smoke` هر پنج `success`. **معیارهای §0 بر پایهٔ همین اجرا هستند.**
**کامیت‌های بعدی (بدون تغییر کد/CI/Compose؛ فقط مستندات یا فایل دستور مالک). جدول زیر «CI فقط‌مستندات» است: نشان می‌دهد pipeline روی این کامیت‌ها هم سبز ماند، ولی مبنای معیارهای پذیرش اپلیکیشن نیست — آن مبنا فقط Run 48946174733 روی `92d1552` است:**
| Commit | محتوا | CI (هر پنج job) |
|---|---|---|
| `b9b3ec3` | مستندات اجرای P-18..P-22 | Run 48990365246 — `success` (روی خود این commit اجرا شد) |
| `a62c47b` | فایل دستور مالک `docs/prompts/PHASE-01-FINAL-DOCUMENTATION-CONSISTENCY-AUDIT.md` | Run 48991318879 — `success` (روی خود این commit اجرا شد) |
| `1a99959` | ممیزی نهایی سازگاری مستندات (اصلاح عبارت‌های کهنهٔ وضعیت) | Run 48991561795 — `success`؛ lint/test/docker/security/compose-smoke همه `success` (روی خود این commit اجرا شد) |
| `b472533` | فایل دستور مالک `docs/prompts/PHASE-01-RESIDUAL-DOCUMENTATION-CLEANUP.md` | Run 48991909804 — `success`؛ هر پنج job `success` (روی خود این commit اجرا شد) |
| `cffbaf8` | پاک‌سازی باقی‌ماندهٔ سازگاری مستندات (README/NEXT/چک‌لیست QA/DECISIONS/DATABASE/گزارش) | Run 48995776741 — `success`؛ هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`؛ روی خود این commit اجرا شد (فقط‌مستندات؛ مبنای معیارهای پذیرش اپلیکیشن نیست) |
| `9f84c3d` | ثبت شواهد CI برای `cffbaf8` در گزارش | Run 48997929729 — `success` (فقط‌مستندات؛ روی خود این commit) |
| `fbcdab3` | فایل دستور مالک `docs/prompts/PHASE-01-FINAL-REPORT-FACTUAL-AUDIT.md` | Run 48998796458 — `success` (فقط‌مستندات) |
| `075c352` | ممیزی صحت گزارش (§3، شمار تست‌ها، تاریخچهٔ CI) | Run 49064239063 — `success`؛ هر پنج job (فقط‌مستندات) |
| `0e34b2c` | فایل دستور مالک `docs/prompts/PHASE-01-COMPLETE-AND-OPEN-PR.md` | Run 49064492470 — `cancelled` (با push بعدی توسط concurrency لغو شد؛ نتیجهٔ موفقیت ادعا نمی‌شود) |
| `9d875d2` | اعلام COMPLETE در گزارش/NEXT/README/CHANGELOG | Run 49064581155 — `success`؛ هر پنج job (فقط‌مستندات) |
| `4a15c93` | ثبت شواهد CI کامیت اعلام COMPLETE (`0e34b2c` لغو‌شده، `9d875d2` موفق) | دو اجرا روی همین SHA: Run 49064697840 (رویداد `push`) و Run 49064841618 (رویداد `pull_request`، پس از ساخت PR #2)؛ هر دو `success` و هر پنج job موفق (فقط‌مستندات؛ بازاعتبارسنجی کد نیست) |
| `5b4c4a1` | فایل دستور مالک `docs/prompts/PHASE-01-PR-LATEST-CI-EVIDENCE-CORRECTION.md` | Runهای 49066939838 (`push`) و 49066944427 (`pull_request`) — `cancelled` (با push بعدی توسط concurrency لغو شدند؛ شکست نیستند) |
| `deb09ee` | افزودن اجراهای `4a15c93` به جدول CI | Run 49067025755 (`push`) و Run 49067029441 (`pull_request`) — هر دو `success`، هر پنج job موفق (فقط‌مستندات) |

محدودیت‌های شفاف: شواهد Docker/PostgreSQL 17.12/Redis 8.2.13 از CI است (sandbox محلی به Docker Hub دسترسی ندارد)؛ اجراهای محلی روی PostgreSQL 16.15 و Redis 7.0.15 بوده‌اند.

## 0. معیارها (PASS / FAIL / BLOCKED / NOT RUN)
| # | معیار | وضعیت | شاهد (محیط، نسخه، فرمان) |
|---|---|---|---|
| 1 | Ruff، format، mypy، import-linter | PASS | job `lint` Run 48946174733؛ محلی: `ruff check`/`format --check`/`mypy apps config tests` (58 فایل، mypy 2.4.1)/`lint-imports` = 3 kept, 0 broken |
| 2 | نصب تمیز از lockfile | PASS | venv تازه: `pip install --require-hashes -r requirements/dev.lock` + `pip check` = No broken requirements؛ CI و `docker build` از lock |
| 3 | `makemigrations --check`، migrate از خالی، rollback، migrate مجدد | PASS | job `test` (PostgreSQL 17.12): `No changes detected`، Apply/Unapply/Apply برای 0001/0002 |
| 4 | تست‌های unit/integration/api با PostgreSQL و Redis واقعی | PASS | CI: **120 passed** (PostgreSQL 17.12، `redis:8.2.13-alpine`)؛ محلی (PG 16/Redis 7): 120 passed |
| 5 | اعتبار OpenAPI | PASS | CI `spectacular --validate`؛ محلی `--fail-on-warn` rc=0 |
| 6 | Docker build | PASS | job `docker` و build چهار ایمیج در `compose-smoke` (Docker 29.4.2، Compose v5.1.3) |
| 7 | Compose config/up، health، endpointها | PASS | `compose-smoke`: migrate exit 0؛ db/redis/backend/worker `running healthy restarts=0`؛ beat `running` (بدون healthcheck)؛ `/health/live`/`ready` ⇒ 200؛ schema `openapi: 3.0.3`؛ لاگ بدون traceback/راز؛ `down` بدون حذف volume |
| 8 | قطع و بازیابی واقعی Redis/DB | PASS | `compose-smoke` روی Redis 8.2.13/PG 17: `ready=503 live=200` بدون جزئیات اتصال؛ پس از start ⇒ `ready=200` |
| 9 | Outbox: termination/recovery | PASS | تست‌های worker-واقعی (SIGKILL، lease، reclaim، worker قدیمی) در CI؛ mutation-verified |
| 9b | Outbox: سقف crash (P-18) | PASS | 5 تابع تست جدید (7 مورد اجرا چون یکی parametrize است؛ تعداد کل 113 ← 120) در CI؛ mutation محلی: حذف سقف ⇒ 6 FAIL، `>` ⇒ 5 FAIL، حذف ownership guard ⇒ 2 FAIL |
| 10 | pip-audit و gitleaks در CI | PASS | job `security`: `pip-audit --require-hashes --disable-pip -r requirements/dev.lock` = No known vulnerabilities (همان فرمان محلی هم)؛ gitleaks 8.30.1: `gitleaks.tgz: OK` سپس `no leaks found` |
| 11 | همهٔ jobهای CI روی آخرین commit کد | PASS | 5/5 روی `92d1552` |
| 12 | نسخهٔ پشتیبانی‌شدهٔ اجزا و pin | PASS | Python 3.13.18، Django 5.2.20 LTS، PostgreSQL 17.12، **Redis 8.2.13 LTS** (تا 2030-09-01 طبق مصوبه)، Actions با SHA کامل؛ جدول §4 |
| — | `docker compose up` **محلی در sandbox** | BLOCKED | daemon بالا آمد ولی `registry-1.docker.io` رد شد (HTTP 403)؛ شاهد معادل از CI |
| — | gitleaks محلی | NOT RUN | فقط CI (PASS) |

## 0.1 وضعیت مصوبات مالک P-18..P-22
| شناسه | وضعیت | خلاصه |
|---|---|---|
| P-18 | اجراشده، PASS | سقف تلاش شامل crash؛ `failed` اتمیک در claim؛ خطای قبلی + `lease_expired_max_attempts`؛ بدون تحویل مجدد؛ `OUTBOX_MAX_ATTEMPTS=N` = حداکثر N تحویل |
| P-19 | اجراشده، PASS | MinIO، volume، متغیرها، `S3_ENDPOINT` و ارجاعات smoke حذف شد؛ هیچ import/runtime وابسته‌ای نبود (120 تست و compose-smoke PASS)؛ قرارداد S3 آینده در اسناد حفظ شد |
| P-20 | اجراشده، PASS | `redis:8.2.13-alpine` در Compose و CI (آخرین تگ 8.2.x در لحظهٔ اجرا؛ `redis-server v=8.2.13`)؛ Celery 5.7.0/kombu 5.7.0/redis-py 8.2.0 سازگار (تست round-trip و Outbox PASS) |
| P-21 | اجراشده، PASS (با یک قید) | checkout v7.0.1 `3d3c42e5…`، setup-python v7.1.0 `6d4fd22b…` (commit امضاشده؛ setup-python release immutable+attestation)؛ `persist-credentials: false`؛ مجوز `contents: read`؛ هشدار Node 20 حذف شد. **قید:** commit gitleaks امضا ندارد؛ یکپارچگی با sha256 همان release (برابر checksums رسمی) |
| P-22 | اجراشده، PASS | uv 0.11.32 در `requirements/uv.txt`؛ `compile.sh [--clean]`؛ بازتولید از صفر بدون هیچ diff؛ نصب با pip؛ uv در ایمیج/CI runtime نیست |

## 0.2 جداسازی شواهد و آمادگی برای بازبینی
**الف) تأییدشده در CI (Run 48946174733 روی `92d1552`):** معیارهای 1 تا 12 و 9b در جدول §0 — lint/mypy/import-linter، نصب از lock، migrate/rollback روی PostgreSQL 17.12، 120 تست با Redis 8.2.13، OpenAPI، build ایمیج‌ها، Compose up و health، قطع/بازیابی Redis و DB، pip-audit و gitleaks. کامیت‌های مستندات بعدی هم CI سبز داشتند (جدول بالا) ولی معیارها با اجرای `92d1552` ثبت شده‌اند.
**ب) بررسی‌های محلی/دستی:** انجام‌شده روی PostgreSQL 16.15 و Redis 7.0.15 (ruff، mypy، 120 تست، mutationها، بازتولید lock از صفر، `pip-audit` روی lock، قطع/بازیابی با `runserver`) — مکمل‌اند نه جایگزین CI. **اجرا نشد:** `docker compose up` محلی (BLOCKED: HTTP 403 از `registry-1.docker.io`)، gitleaks محلی (NOT RUN؛ فقط CI)، تست‌های محلی روی نسخه‌های دقیق PostgreSQL 17/Redis 8.2.13 (فقط CI).
**ج) ریسک‌های باقی‌مانده و تصمیم‌های مالک:** commit gitleaks v8.30.1 امضا ندارد (یکپارچگی فقط با sha256 همان release، F-17)؛ تگ ایمیج‌های `python:3.13-slim-bookworm` و `postgres:17-bookworm` شناورند و digest پین نشده (V-01: pin برای انتشار)؛ ارتقای دوره‌ای Redis 8.2.x و Actions نیازمند تکرار تأیید امضا/checksum است؛ P-17 و OQها دست‌نخورده‌اند و تصمیمی دربارهٔ آن‌ها گرفته نشده.
**د) وضعیت و تأیید مالک:** Phase 01 با تأیید صریح مالک (2026-12-13) **COMPLETE** اعلام شد [تاریخی: در آن زمان برای بازبینی ارسال می‌شد؛ بعداً مالک PR #2 را ادغام کرد، به وضعیت جاری بالای گزارش نگاه کنید]. این اعلام فقط دربارهٔ پایهٔ Backend Phase 01 و معیارهای پذیرش همین گزارش است. مبنای اعتبارسنجی پیاده‌سازی: commit کد `92d1552` و Run 48946174733 (هر پنج job موفق)؛ کامیت‌های بعدی فقط مستندات/فایل دستور مالک‌اند و CI آن‌ها اعتبارسنجی مجدد کد نیست. محدودیت‌ها و موارد تأییدنشده (بندهای ب و ج بالا) سرجایشان باقی‌اند؛ P-17 و همهٔ OQها باز و حل‌نشده‌اند. [تاریخی در زمان ارسال PR: ادغام هنوز انجام نشده بود و با مالک بود؛ ادغام بعداً انجام شد]؛ Phase 02 شروع نشده است.

## 1. تاریخچهٔ CI
| Run | Commit | نتیجه | توضیح |
|---|---|---|---|
| 44658903077 / 44803172877 | `4396020` / `a999f2c` | failure | `TemplateDoesNotExist` Swagger ⇒ `TEMPLATES` (F-07) |
| 44804333366 | `4f1d79c` | failure | خطای طراحی تست lease (تست، نه سرویس) ⇒ اصلاح با اتصال مستقل |
| 48776190571 | `d065baf` | success | اصلاح تست lease؛ 110 passed (PostgreSQL 17.12، Redis 8.4.10) |
| 48942861153 | `a0a5cf5` | failure | ایمیج MinIO قابل pull نبود ⇒ P-19 |
| 48943125739 | `ad7b600` | failure | `celery beat` `PermissionError` روی `/app` ⇒ schedule در `/tmp` |
| 48943365486 | `1647809` | success | پس از رفع beat؛ پنج job (کد پیش از افزودن مرحلهٔ rollback و outage به CI) |
| 48943646778 | `cb0070a` | success | کد نهایی دور قبل |
| 48945864513 | `7f2ff2e` | success | workflow موقت verify |
| 48946161306 | `67bc3cd` | cancelled | جایگزین شد (concurrency)؛ این commit یک E501 ruff داشت که من پیش از push ندیدم |
| **48946174733** | **`92d1552`** | **success** | **SHA کد نهایی** (رفع E501) |

## 2. یافته‌ها
| # | شدت | یافته | وضعیت |
|---|---|---|---|
| F-11 | Important | beat در Compose کرش می‌کرد | رفع‌شده |
| F-12 | Medium | خطای mypy 2.4 در تست جدید | رفع‌شده |
| F-13 | Important | ایمیج MinIO قابل pull نیست | **بسته** — P-19 (حذف) |
| F-14 | Important | Redis 8.4 EOL | **بسته** — P-20 (8.2.13 LTS) |
| F-15 | Medium | پیام سمی بی‌نهایت worker را می‌کشت | **بسته** — P-18 |
| F-16 | Low | Actions/gitleaks عقب و Node 20 | **بسته** — P-21 |
| F-17 | Low | commit gitleaks امضا ندارد؛ فقط checksum همان release | **پذیرفته‌شده با قید**؛ ارتقای بعدی نیازمند تکرار بررسی |

## 3. یافته‌های ممیزی ایستا (دور قبل) — تاریخی
شدت: Important = رفتار نادرست/ناامن قابل‌اثبات از روی کد؛ Medium؛ Low. ستون «شاهد» در جدول زیر **تاریخی** است و وضعیت زمان ممیزی اولیهٔ ایستا (commit `4f1d79c`) را نشان می‌دهد؛ عبارت «NOT RUN» در آن ستون یعنی «در آن زمان اجرا نشده بود» و عمداً بازنویسی نشده است. وضعیت اجرای بعدی، فقط در سطح کل مجموعهٔ تست و با شواهد CI (PostgreSQL 17.12 و Python 3.13.18 در همهٔ اجراها):
- Run 44804333366 روی `4f1d79c` (Redis 8.4.8): 109 passed، 1 failed — تست lease مربوط به F-02 شکست خورد؛ علت خطای طراحی خود تست بود (§1)؛ بقیهٔ تست‌های نام‌برده در همان اجرا PASS شدند.
- Run 48776190571 روی `d065baf` (Redis 8.4.10): 110 passed — اولین اجرای کاملاً موفق پس از اصلاح تست.
- Run 48943646778 روی `cb0070a` (Redis 8.4.10): 113 passed — کد نهایی دور قبل از مصوبات P-18..P-22.
- **Run 48946174733 روی `92d1552` (Redis 8.2.13): 120 passed — تنها مبنای معیارهای پذیرش کد.** اجراهای قبلی تاریخی‌اند و جایگزین یا مکمل این مبنا نیستند.
(نگاشت تک‌به‌تک هر تست به هر Run بررسی نشده؛ ادعا فقط در سطح نتیجهٔ کل مجموعه است.)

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

## 4. نسخه‌ها و منابع (`docs/DECISIONS.md` §1.2، 2026-12-12)
| مورد | نسخه | منبع |
|---|---|---|
| Python | 3.13.18، EOL 2029-10-31 | endoflife.date (نسخهٔ ذخیره‌شده) |
| Django | 5.2.20 LTS، EOL 2028-04-30 | endoflife.date + lock |
| PostgreSQL | 17.12 (CI) | لاگ CI |
| Redis | 8.2.13-alpine (`redis-server v=8.2.13`؛ index digest `sha256:c2f846a0f0768d6b8049518442de3de14b71e07e12a1450fcb2573602ac0dcf3`) | `git ls-remote redis/redis`؛ اجرای CI |
| کتابخانه‌ها | DRF 3.18.3، drf-spectacular 0.30.0، Celery 5.7.0، redis-py 8.2.0، psycopg 3.3.10، gunicorn 23.0.0، pytest 9.2.0، ruff 0.17.7، mypy 2.4.1، import-linter 2.17، pip-audit 2.10.1 | lockfileها (hash) |
| `actions/checkout` | v7.0.1 = `3d3c42e5aac5ba805825da76410c181273ba90b1` (commit `verified: valid`) | GitHub API از runner |
| `actions/setup-python` | v7.1.0 = `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (commit `verified: valid`؛ `gh release verify` ✓ immutable) | همان |
| gitleaks | v8.30.1، commit `83d9cd684c87d95d656c1458ef04895a7f1cbd8e` (unsigned)، linux_x64 sha256 `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb` | checksums رسمی release؛ `sha256sum -c` OK |
| uv | 0.11.32 | `requirements/uv.txt` |

## 5. فایل‌های ایجادشده/تغییرکرده
- `backend/`: `pyproject.toml`, `manage.py`, `config/{__init__,asgi,wsgi,celery,urls}.py`, `config/settings/{base,dev,test,prod}.py`, `apps/common/{apps,exceptions,middleware,money,request_context,tasks}.py`, `apps/common/models/{base,fields,idempotency,outbox}.py`, `apps/common/services/{idempotency,outbox}.py`, `apps/common/api/{errors,health,idempotent,pagination,permissions,serializers,urls,views}.py`, `apps/common/contracts/__init__.py`, `apps/common/migrations/{0001_extensions,0002_idempotency_outbox}.py`, `.dockerignore`، و `tests/` (unit: 2 فایل؛ integration: 4 فایل؛ api: 5 فایل + `urls.py`).
- `deploy/docker/Dockerfile.backend`, `deploy/compose/compose.dev.yml`, `.env.example`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`.
- مستندات: `README.md`, `NEXT.md`, `CHANGELOG.md`, `docs/{DECISIONS,DATABASE,API,TESTING,DEPLOYMENT}.md`, `docs/qa/PHASE-01-ENV-CHECKLIST.md`, این گزارش.
- **افزوده‌شده در دور اعتبارسنجی محیط (2026-12-12):** `backend/requirements/{prod,dev}.lock`, `backend/tests/integration/{test_outbox_recovery,outbox_worker_process}.py`, `deploy/scripts/compose-smoke.sh`؛ تغییر: `.github/workflows/ci.yml`, `deploy/docker/Dockerfile.backend`, `deploy/compose/compose.dev.yml` (beat)، `backend/pyproject.toml` (توضیح)، `docs/{DECISIONS,TESTING,DEPLOYMENT}.md`, `NEXT.md`, `CHANGELOG.md`, `docs/qa/PHASE-01-ENV-CHECKLIST.md`, این گزارش.
- **افزوده/تغییر در دور مصوبات P-18..P-22 (2026-12-12):** `backend/requirements/{uv.txt,compile.sh}`، بازتولید `backend/requirements/{prod,dev}.lock`، `backend/apps/common/services/outbox.py`، `backend/tests/integration/test_outbox_recovery.py`، `backend/config/settings/base.py` (حذف `S3_ENDPOINT`)، `.github/workflows/ci.yml` (SHA pin، Redis 8.2.13، gitleaks 8.30.1)، `deploy/compose/compose.dev.yml` (حذف MinIO، Redis 8.2.13)، `deploy/scripts/compose-smoke.sh`، `.env.example`، `docs/{DECISIONS,DATABASE,DEPLOYMENT,TESTING,ROADMAP}.md`، `NEXT.md`، `CHANGELOG.md`، `docs/qa/PHASE-01-ENV-CHECKLIST.md`، این گزارش. (workflow موقت `tmp-verify-pins.yml` فقط برای خواندن SHA/امضا ساخته و در همان کار حذف شد.)

## 6. انحراف از مستندات (ثبت‌شده)
Outbox ستون‌های `status`, `available_at`, `locked_until`, `last_error` و ایندکس جزئی متفاوت دارد (در `docs/DATABASE.md` به‌روز شد). `user_id` در idempotency تا Phase 02 بدون FK است. CORS فعال نشد (کلاینت cross-origin وجود ندارد). تصمیم‌های D-18..D-23 و P-02/03/04/05/12/13 دست‌نخورده‌اند؛ هیچ ماژول دامنه/درگاه/SMS/Push اضافه نشد.

## 7. گام بعد (اقدام مالک)
همهٔ معیارهای اجباری PASS هستند و Phase 01 با تأیید مالک COMPLETE اعلام شده است. بازبینی و [تاریخی] ادغام PR با مالک بود (Claude ادغام یا self-approve نکرد)؛ مالک بعداً ادغام کرد. آیتم‌های اختیاری آینده: ارتقای دوره‌ای Redis 8.2.x/Actions با تکرار تأیید امضا؛ اگر بخواهید gitleaks با امضای مستقل تأیید شود باید upstream آن را ارائه کند.
