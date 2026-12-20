# NEXT — دستورالعمل ادامهٔ پروژه

> این فایل مهم‌ترین مرجع ادامهٔ کار است. در ابتدای هر نشست بخوانید و پس از پایان هر مرحله به‌روز کنید.
> آخرین به‌روزرسانی: 2026-12-20 (M2.7 native: PR #24 Draft/ادغام‌نشده؛ کد/native اعتبارسنجی‌شده `94b9c4c31b2c4b3c1df91991342e0c76b88a61b3`؛ آخرین HEAD docs-only پیش از همگام‌سازی جاری `c817f06b0247136c4126a7bf9c0a5979d0d24873`، CI موبایل ۲/۲ و بک‌اند ۵/۵ در push و pull_request؛ جزئیات: `docs/reports/PHASE-02-M2.7-REPORT.md`). **[تاریخی]** به‌روزرسانی قبلی: 2026-12-16 (M2.6 تکمیل و ادغام‌شده: PR #17، squash، merge commit `cd72e34763891e6f82f2e5ddcc59867047b8f759`؛ CI پیش از ادغام روی HEAD `5d45a6cc66ccfd26561ab0fe8ecf1dba7786139c`: push `49708325663` / pull_request `49708333422` ۵/۵؛ post-merge push Run `49711381479` ۵/۵؛ گزارش: `docs/reports/PHASE-02-M2.6-REPORT.md`. M2.7: P-01/P-16 با کامنت مالک روی Issue #18 (2026-12-16T16:31:38Z) Approved و در DECISIONS ثبت شدند؛ Draft PR #19 (همگام‌سازی اسناد) در انتظار بازبینی؛ اجرای کد M2.7 فقط پس از دستور شروع صریح و در PR جدا). به‌روزرسانی قبلی: 2026-12-15 (M2.5/audit با PR #11 ادغام شد (`2762c21ca305fba032604e40861f0a5190cb2410`، post-merge Run `49515260728` ۵/۵)؛ وضعیت پس از آن در PR #12 (`ec651b672c5740497199e72500175ae550e1b1d2`، Run `49520914599` ۵/۵)؛ دستور اجرایی M2.6 با PR #15 ادغام شد: `main`=`780570082b3f709be2e566b2d0b5d9b573ccf34b`، post-merge push Run `49522947269` هر ۵ job موفق. کد M2.6 هنوز شروع نشده؛ شروع آن طبق دستور مالک در Issue #13 پس از همین PR همگام‌سازی. PR #4 باز و دست‌نخورده است). به‌روزرسانی قبلی: 2026-12-14 (M2.4/RBAC در PR #8 با squash ادغام شد؛ main=`3c01047b89c32a40c5e2d86fba1bd6c41dcc4062`؛ CI پس از ادغام (Run `49237768372`) هر ۵ job موفق است؛ CI پیش از ادغام روی HEAD `1bea0689aa66d59cb3fd4a41d6ee10101a208872` در هر دو event پنج job موفق و 376 تست موفق داشت. مرحلهٔ بعد M2.5/audit است؛ دستور اجرا در `docs/prompts/PHASE-02-EXECUTION-M2.5.md` ثبت شده. PR #4 باز و دست‌نخورده است). به‌روزرسانی قبلی: 2026-11-19 (FINAL PHASE 00).

## 1. وضعیت فعلی

- **وضعیت جاری (2026-12-16): Phase 01 و M2.1–M2.6 از Phase 02 در `main` ادغام شده‌اند.** Phase 01: PR #2 (`a1a8980`). M2.1/M2.2: PR #5 (`286fcb7`). M2.3: PR #6 (`cee759b`). M2.4/RBAC: PR #8، commit `3c01047b89c32a40c5e2d86fba1bd6c41dcc4062`. M2.5/audit: PR #11، squash commit `2762c21ca305fba032604e40861f0a5190cb2410`؛ CI پس از ادغام Run `49515260728` هر ۵ job موفق است. گزارش: `docs/reports/PHASE-02-M2.5-REPORT.md`. **دستور اجرایی M2.6 (پروفایل کاربر و `/me`، فقط Backend) در `docs/prompts/PHASE-02-EXECUTION-M2.6.md` ثبت و با PR #15 در `main` ادغام شده است (`main`=`780570082b3f709be2e566b2d0b5d9b573ccf34b`؛ CI پس از ادغام Run `49522947269` ۵/۵).** **M2.6 (پروفایل و `/api/v1/me`، فقط Backend) تکمیل و ادغام شده است:** PR #17 (squash، 2026-12-16T03:36:11Z)، merge commit `cd72e34763891e6f82f2e5ddcc59867047b8f759`؛ CI پیش از ادغام روی HEAD `5d45a6cc66ccfd26561ab0fe8ecf1dba7786139c` (push `49708325663` / pull_request `49708333422`، هر دو ۵/۵) و post-merge push Run `49711381479` (۵/۵)؛ گزارش `docs/reports/PHASE-02-M2.6-REPORT.md`. پیشنهادهای P-26..P-29 و OQ-LEGAL-PRIVACY (DELETE /me) تأییدنشده/باز‌اند. **وضعیت جاری M2.7 (2026-12-20):** PR #19 (اسناد) ادغام شده است. پیاده‌سازی M2.7 در PR #20 (`hamdanesh-phase-02-m2.7`)، CI موبایل در PR #22، گزارش تصمیم/موانع در PR #23 و اسکلت native در PR #24 (`hamdanesh-phase-02-m2.7-native`) قرار دارد؛ همه Draft و ادغام‌نشده‌اند (PR #21 همگام‌سازی NEXT/اسناد). P-32 و P-30 (مشروط) Approved‌اند؛ P-31، `intl: any`، `flutter_lints`، OQ-CAL/BRAND/SMS باز. M2.8 شروع نشده است. PR #4 باز و دست‌نخورده است. **[تاریخی — snapshot 2026-12-16 در ادامه؛ جاری نیست]** «M2.7 هنوز شروع نشده است؛ P-01 و P-16 Approved‌اند» (Issue #18، 2026-12-16T16:31:38Z؛ ثبت در `docs/DECISIONS.md`): Riverpod 3.x بدون codegen؛ زبان‌ها fa(پیش‌فرض)+en؛ ARB+`gen_l10n`؛ gettext/`.po`/`LocaleMiddleware` (اجرای Backend آن جدا زمان‌بندی می‌شود)؛ شمسی خارج از دامنه تا OQ-CAL. Draft PR #19 اسناد (تصمیم‌یار، NFR کارایی `docs/architecture/PERFORMANCE-AND-UX-NFR.md`، prompt `docs/prompts/PHASE-02-M2.7-EXECUTION.md`) را همگام می‌کند و تا بازبینی مستقل Draft می‌ماند؛ کدنویسی M2.7 فقط پس از ادغام PR #19 در `main` و دستور شروع صریح مالک، در PR/شاخهٔ جدا. [پایان snapshot تاریخی؛ PR #19 ادغام و M2.7 در PR #20/#24 در حال اجراست.] OQ-CAL، OQ-BRAND، OQ-SMS باز؛ کتابخانهٔ HTTP و CI موبایل بدون تأیید جدا ممنوع. M2.8 شروع نشده؛ Gate: P-15 پیش از M2.8، OQ-SMS پیش از OTP واقعی؛ پرسش اعطای `audit.security_event.resolve` و سایر OQها باز می‌مانند. PR #4 همچنان باز و دست‌نخورده است. جزئیات: گزارش‌های Phase 01 و M2.3–M2.5.
- **[تاریخی] مرحلهٔ جاری قبلی (2026-11-19):** Phase 00 — منتظر تأیید مالک بود؛ PR #1 ادغام شد (`main` = `5a5cc53`).
- **تصمیم‌های قطعی:** D-18 (محدودهٔ MVP)، D-19 (تومان، پسوند `_toman`)، D-20 (بازار پروژه‌ها در MVP نیست)، D-21 (اعلان MVP فقط Inbox درون‌برنامه‌ای)، D-22 (شناسه‌ها UUIDv4)، D-23 (حذف موقت ستون `currency` از ۱۱ جدول MVP؛ ۷ جدول آینده و OQ-09 خارج از این تصمیم‌اند؛ `IRT` تأییدنشده) — در `docs/DECISIONS.md`.
- **تصمیم‌های فنی تأییدشده:** P-02، P-03، P-04، P-05، P-06، P-12، P-13 (P-06 طبق اختیار مالک در 2026-12-13 Approved شد؛ بخش 3.3).
- مخزن: `asalar75/HAMDANESH`؛ [تاریخی: پیش از ادغام Phase 01، `main` = `5a5cc53` و فقط Phase 00 بود.] اکنون `main` شامل Phase 01 ادغام‌شده (`a1a8980`) است: کد اجرایی Backend، migrationهای دیتابیس (فقط جدول‌های `common`) و Compose/CI توسعه وجود دارد؛ هیچ سرویس خارجی/پولی ایجاد نشده و هیچ ماژول دامنه ساخته نشده است. (جملهٔ قبلی «هیچ کد اجرایی، دیتابیس، سرور...» مربوط به Phase 00 بود و تاریخی است.)
- **Phase 01 اجرا شده است (شاخهٔ `hamdanesh-phase-01`)؛ [وضعیت 2026-12-13 بالا: ادغام‌شده در `main`].** (جملهٔ قبلی 2026-11-20: «آماده است ولی اجرا نشده».)

## 2. آخرین مرحلهٔ تکمیل‌شده

Phase 00 (ادغام‌شده): ۱۳ فایل مستند (README، CLAUDE، CHANGELOG، NEXT و ۹ فایل `docs/`) به‌همراه `docs/reports/PHASE-00-REPORT.md`؛ در آن زمان تست محصولی نبود (کدی نوشته نشده بود — [تاریخی]). **Phase 01** — **وضعیت جاری: ادغام‌شده در `main`** (PR #2، Squash، `a1a8980`، 2026-12-13؛ اعتبارسنجی کد: CI Run 48946174733 روی `92d1552`؛ `docs/reports/PHASE-01-REPORT.md`). [تاریخی: پیش از ادغام این جمله «روی `hamdanesh-phase-01` در انتظار بازبینی مالک» بود.]

## 3. محدودهٔ MVP، تصمیم‌ها و موارد باز

### 3.1 محدودهٔ MVP (D-18) — قطعی
**در MVP:** ثبت‌نام/ورود · پروفایل کاربر و متخصص · مدارک و اعتبارسنجی متخصص · دسته‌بندی و جستجوی متخصص · درخواست مشاوره · رزرو و مدیریت زمان · چت متنی · پرداخت آنلاین · کیف پول و تراکنش‌های مالی · پنل مدیریتی ضروری · اعلان درون‌برنامه‌ای (D-21).
**خارج از MVP (حذف نشده؛ فازهای بعد):** شبکه اجتماعی و پست · انجمن و پرسش‌وپاسخ · امتیاز و نظر عمومی · دوره و وبینار · بازار پروژه‌ها (D-20؛ بدون جدول و API در MVP) · هوش مصنوعی · خدمات سازمانی · تماس صوتی/تصویری · Push/SMS اعلان · تبلیغات و درآمدزایی پیشرفته.
فازهای MVP: 01–06، هستهٔ 11 (M11.1–M11.5) و 12. فازهای 07–10 پس از MVP‌اند (`docs/ROADMAP.md`).

### 3.2 واحد پول (D-19) و شناسه‌ها (D-22) و اعلان (D-21) — قطعی
- مبلغ: عدد صحیح به **تومان**؛ هر فیلد/ستون مبلغ پسوند `_toman` دارد؛ تبدیل ریال/تومان فقط در Adapter درگاه (OQ-PSP-UNIT باز است).
- شناسه‌ها: UUIDv4 (`uuid.uuid4` در Django یا `gen_random_uuid()`)؛ UUIDv7 استفاده نمی‌شود.
- اعلان: فقط Inbox درون‌برنامه‌ای (وضعیت خوانده‌شدن، زمان ایجاد، نوع، سطح critical)؛ Push/SMS پس از MVP؛ معماری برای افزودن Provider بعدی آماده است (`docs/ARCHITECTURE.md` §12).

### 3.3 تصمیم‌های فنی تأییدشده

| شناسه | تصمیم | وضعیت | تاریخ |
|---|---|---|---|
| P-02 | `import-linter` برای مرز ماژول‌ها در CI | تأییدشده | 2026-11-19 |
| P-03 | `drf-spectacular` برای OpenAPI | تأییدشده | 2026-11-19 |
| P-04 | Celery با Redis؛ زیرساخت قابل‌استفاده، نه الزام ناهمگام‌سازی همه‌چیز | تأییدشده | 2026-11-19 |
| P-05 | UUIDv4 برای همهٔ شناسه‌های اصلی (D-22) | تأییدشده | 2026-11-19 |
| P-12 | monorepo: `backend/ mobile/ admin/ deploy/ docs/` | تأییدشده | 2026-11-19 |
| P-13 | GitHub Actions + `gitleaks` (`--redact`) + `pip-audit` | تأییدشده | 2026-11-19 |

سایر پیشنهادها (P-07 تا P-11، P-14 تا P-15، P-17) همچنان «پیشنهادی»‌اند و دستیار آن‌ها را تأیید نمی‌کند؛ P-17 (مرز فاز 05/06) پیش از آغاز Phase 05 تأیید شود. P-06 با اختیار مالک Approved است.

### 3.4 سؤالات باز (بدون تصمیم دستیار)
| مورد | توضیح |
|---|---|
| OQ-LEGAL، OQ-LEGAL-PAY، OQ-LEGAL-PRIVACY | بررسی حقوقی؛ مانع شروع Phase 01 نیست، مانع انتشار و خدمات حساس است |
| OQ-01 | مدل کمیسیون و سیاست لغو |
| OQ-04 | بودجه و اندازهٔ تیم |
| OQ-SMS | کانال تحویل OTP ورود (جدا از اعلان‌ها؛ تا تصمیم مالک Adapter ساختگی) |
| OQ-PSP، OQ-PSP-UNIT | انتخاب درگاه و واحد پولی آن |
| OQ-HOST، OQ-CAL، OQ-E2EE | میزبانی، تقویم، رمزنگاری سرتاسری |
| OQ-06، OQ-07 | امتیاز/نظر، گزارش و تیکت (پس از MVP؛ نیازمند تصمیم نهایی) |
| OQ-09 | کد ارز و وضعیت ۷ جدول آینده‌ای که `currency` دارند، و انتشار ارز در API؛ `IRT` **تأییدنشده** است. ستون از ۱۱ جدول MVP حذف شده (D-23) |
| سایر | OQ-PUSH، OQ-RTC، OQ-AI، OQ-ORG، OQ-REG، OQ-MON، OQ-BRAND، OQ-STORE، OQ-IDV، OQ-LEGAL-CONTENT: پس از MVP/بعداً؛ فهرست کامل در `docs/DECISIONS.md` |
| حل‌شده | OQ-02، OQ-03، OQ-05، OQ-08 (و D-18..D-23، P-02/03/04/05/12/13؛ OQ-09 همچنان باز است) |

### 3.5 ستون `currency` — تصمیم گرفته‌شده (D-23، گزینه A)
مالک گزینه A را تأیید کرد: ستون `currency` **موقتاً از ۱۱ جدول MVP حذف شد** (experts_services، booking_bookings، consultations_consultations، payments_orders/payments/refunds/invoices، ledger_accounts/lines، wallet_wallets/withdrawal_requests). UQها بدون `currency` شدند. سؤال انتخاب A/B/C **بسته** است. هیچ default/CHECK/کد ارز جایگزین اضافه نشد؛ واحد همچنان تومان صحیح با `_toman` (D-19).

**هنوز باز (OQ-09):** کد ارز، وضعیت ۷ جدول آینده 🔜 (subscriptions_plans، learning_courses، learning_webinars، organizations_services، projects_projects، projects_bids، projects_contracts) و انتشار ارز در API. D-23 شامل آن ۷ جدول نیست و `IRT` تأییدنشده است.

## 4. [تاریخی — اجراشده و ادغام‌شده؛ دستور اجرایی فعلی نیست] مرحلهٔ بعد: Phase 01 — زیرساخت Backend، تنظیمات، Docker و دیتابیس

> **هشدار:** کل بخش 4 (پیش‌شرط، وظایف، فایل‌ها، تست‌ها، معیارهای پذیرش و شرایط پایان) متن برنامه‌ریزی Phase 01 در 2026-11-19/20 است که اجرا و در `main` ادغام شده (PR #2). فقط برای سابقه نگه داشته شده؛ **کار تازه‌ای از آن استخراج نشود.** مرحلهٔ بعدی پیشنهادی Phase 02 است ولی شروع نشده و فقط با دستور صریح مالک.

**پیش‌شرط شروع:** تأیید مالک روی Phase 00 (ادغام PR #1) و **دستور صریح و جدید او برای شروع Phase 01**. تصمیم‌های فنی لازم (P-02/03/04/05/12/13) تأیید شده‌اند. (در زمان نگارش این بند اجرا نشده بود؛ وضعیت 2026-12-12: اجرا و اعتبارسنجی شده — بالا را ببینید.)

شاخه: `hamdanesh-phase-01` (از `main` پس از ادغام Phase 00، یا از شاخهٔ Phase 00 اگر مالک چنین دستور دهد).

### وظایف دقیق
1. **اسکلت Django** در `backend/`: پروژهٔ `config` با تنظیمات `base/dev/test/prod`، ASGI/WSGI، `apps/common`.
2. **ابزار کیفیت**: `pyproject.toml`، ruff (lint+format)، mypy تدریجی، pre-commit.
3. **Docker**: `deploy/docker/Dockerfile.backend`، `deploy/compose/compose.dev.yml` با `postgres`, `redis` (MinIO طبق P-19 حذف شد؛ object storage در Phase 01 provision نمی‌شود)، `.env.example` با مقادیر ساختگی.
4. **مدل پایه** (UUIDv4، `created_at`, `updated_at`)، مهاجرت اول فعال‌کنندهٔ `pgcrypto/pg_trgm/btree_gist`.
5. **پایهٔ API**: DRF، OpenAPI (drf-spectacular)، قالب خطا و صفحه‌بندی طبق `docs/API.md`، `X-Request-ID`، endpointهای `health/live` و `health/ready`.
6. **Idempotency و outbox**: مدل‌های `common_idempotency_keys` و `common_outbox_events` + سرویس/دکوراتور و تست‌ها.
   - **مبلغ (D-19):** نوع/اعتبارسنجی مبلغ تومان صحیح در `common` (بدون float؛ نام صریح با پسوند `_toman`) و قالب فیلد مبلغ در OpenAPI با توضیح «تومان»؛ هنوز هیچ Adapter درگاه ساخته نمی‌شود.
7. **CI** (GitHub Actions، حداقل): lint (ruff)، تست‌های موجود با PostgreSQL/Redis، `import-linter`، `pip-audit` (وابستگی‌های Python)، `gitleaks` با `--redact` (بدون چاپ راز در لاگ)، build Docker.
   - Celery/Redis: worker و beat در Compose به‌عنوان زیرساخت قابل‌استفاده (تسک نمونه/outbox)؛ لازم نیست همهٔ عملیات ناهمگام شوند.
8. **مستندات**: به‌روزرسانی `README.md` (راه‌اندازی محلی)، `docs/DEPLOYMENT.md` (بخش محلی)، `docs/TESTING.md`، `CHANGELOG.md`، `docs/DECISIONS.md`.
9. نسخه‌های Python/Django/PostgreSQL/Redis: **در همان زمان با بررسی نسخه‌های پشتیبانی‌شدهٔ روز** انتخاب و در `DECISIONS.md` ثبت شود (در Phase 00 عمداً عدد قطعی ثبت نشده).

**خارج از Phase 01:** هیچ ماژول دامنه (identity، notifications و ...)، جدول مالی یا Provider اعلان/OTP ساخته نمی‌شود.

### فایل‌هایی که باید ایجاد شوند
`backend/manage.py`, `backend/config/**`, `backend/apps/common/**`, `backend/pyproject.toml`, `backend/Dockerfile` (یا `deploy/docker/Dockerfile.backend`)، `deploy/compose/compose.dev.yml`, `.env.example`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `backend/tests/**`.

### فایل‌هایی که باید اصلاح شوند
`README.md`, `CHANGELOG.md`, `NEXT.md`, `docs/DEPLOYMENT.md`, `docs/TESTING.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md` (در صورت تغییر برنامه).

### تست‌های موردنیاز
- واحد: نوع مبلغ تومان (رد اعشار و مقادیر نامعتبر)، قالب خطا، صفحه‌بندی cursor، دکوراتور Idempotency (کلید جدید/تکراری/بدنهٔ متفاوت/همزمان).
- یکپارچگی: مهاجرت از صفر روی PostgreSQL واقعی؛ outbox (ثبت در همان تراکنش، انتشار، retry).
- API: `/health/live` و `/ready`، `X-Request-ID`، تطبیق با OpenAPI.
- CI: اجرای کامل pipeline سبز؛ اسکن راز بدون یافته.

### معیارهای پذیرش
1. `docker compose up` سرویس‌ها را بالا می‌آورد و `/api/v1/health/ready` سالم است.
2. همهٔ تست‌ها در CI سبزند و مهاجرت‌ها از صفر اجرا می‌شوند.
3. هیچ راز یا `.env` واقعی در مخزن نیست.
4. OpenAPI با drf-spectacular تولید می‌شود و قالب خطا/صفحه‌بندی با `docs/API.md` یکسان است.
5. مرز ماژول‌ها با `import-linter` در CI بررسی می‌شود (P-02).
6. مستندات به‌روز و بدون تناقض.

### شرایط پایان Phase 01
تمام معیارهای بالا + PR باز و بازبینی‌شده + گزارش نهایی ۱۰بندی + **توقف و انتظار برای تأیید مالک**؛ سپس `NEXT.md` برای Phase 02 به‌روز شود.

## 5. محدودیت‌های ثابت (همیشه)

بدون حذف/بازنویسی تاریخچه؛ بدون تغییر `main` بدون تأیید؛ بدون راز در مخزن؛ بدون فعال‌سازی سرویس پولی/خارجی بدون تأیید؛ بدون ادعای قانونی قطعی بدون منبع معتبر؛ فناوری‌ها بدون تأیید تغییر نمی‌کنند. جزئیات: `CLAUDE.md`.

## 6. جدول فازها (خلاصه)

| فاز | وضعیت | MVP؟ |
|---|---|---|
| 00 بررسی و مستندات | تکمیل و ادغام‌شده (PR #1)؛ اصلاح نهایی طبق D-18 تا D-23 | ✔ |
| 01 زیرساخت Backend | تکمیل و ادغام‌شده در `main` (PR #2، Squash، `a1a8980`، 2026-12-13) | ✔ |
| 02 | M2.1–M2.5 تکمیل و در `main` ادغام‌شده؛ M2.6 (Backend `/me`) تکمیل و ادغام‌شده (PR #17)؛ M2.7: [تاریخی: کد فقط پس از ادغام PR #19 و دستور شروع] — اکنون در Draft PR #20/#22/#23/#24 در حال اجرا و ادغام‌نشده؛ M2.8 شروع‌نشده | ✔ |
| 03 تا 06 | طبق `docs/ROADMAP.md` | ✔ |
| 07 تا 10 | پس از MVP | ✘ |
| 11 | هستهٔ ادمین (M11.1–M11.5) در MVP؛ بقیه پس از MVP | ✔ جزئی |
| 12 | انتشار MVP پس از 01–06 و هستهٔ 11 | ✔ |

## 7. مرز مسئولیت فازهای 05 و 06 (برای زمان رسیدن به آن‌ها)

جهت وابستگی فقط **06 → 05** است؛ فاز 05 به هیچ پیاده‌سازی از 06 وابسته نیست (جزئیات: `docs/ROADMAP.md` و `docs/ARCHITECTURE.md` §11؛ P-17).

**فاز 05 (رزرو/مشاوره/چت متنی) باید:**
1. قرارداد را در `common/contracts` تعریف کند: `PaymentsPort`، DTOها و طرح رویدادها (`payment.succeeded`، `booking.cancelled` با `refund_percent`، `consultation.completed` با `release_after` و ...).
2. ماشین وضعیت رزرو را کامل کند: `held → confirmed | expired | cancelled`؛ hold با `hold_expires_at` و job انقضا؛ تأیید **فقط** با رویداد `payment.succeeded`.
3. قیمت را به‌صورت snapshot و به تومان صحیح نگه دارد؛ `order_id` را `uuid NULL` **بدون FK** بسازد.
4. `FakePaymentsAdapter` فقط برای dev/test بسازد و تست‌های قرارداد را بنویسد.
5. **نسازد:** هیچ جدول/کد `ledger_*`, `payments_*`, `wallet_*`، تماس با PSP یا ورودی دفترکل.

**فاز 06 (مالی) باید:**
1. دفترکل، پرداخت واقعی، کیف پول، کمیسیون/escrow، بازپرداخت و تسویه را پیاده‌سازی و `PaymentsPort` را واقعاً پیاده کند.
2. FK مربوط به `order_id` را با مهاجرت به `booking_bookings` و `consultations_consultations` بیفزاید.
3. Adapter درگاه را با تبدیل ریال/تومان **فقط در Adapter** و تست واحد بسازد (D-19؛ قرارداد واحد پول درگاه پیش از انتخاب نهایی بررسی شود).
4. همان تست‌های قرارداد فاز 05 را روی پیاده‌سازی واقعی سبز کند و Fake را از مسیر اجرا خارج کند.

## M2.7 native scaffold (PR #24، 2026-12-20، Draft)
- شاخهٔ `hamdanesh-phase-02-m2.7-native`: پروژه‌های native واقعی (Flutter 3.38.5)، `pubspec.lock` اصیل، قواعد backup و CI native؛ جزئیات و شواهد در `docs/reports/PHASE-02-M2.7-REPORT.md` §۳‑پ.
- wiring افزونه‌های iOS با Swift Package Manager در Xcode project تولیدشده فعال و در CI با تست ایستا بررسی می‌شود؛ CI Android debug/release و ۴۱ تست موفق + ۱ golden skip مستند. هنوز باز: build iOS (ران‌نر macOS تأییدنشده)، تست دستگاه/emulator، P-31، `intl: any`، `flutter_lints`، golden baseline، ماندگاری locale، OQ-CAL/BRAND/SMS. هیچ merge بدون تأیید صریح مالک.
- شواهد CI روی HEAD بالا: Flutter native push `50581226411` / pull_request `50581231094` (۲/۲ job)، backend push `50581226423` / pull_request `50581231067` (۵/۵ job)؛ Flutter 3.38.5 / Dart 3.10.4، analyze clean، `+41 ~1`. APK release فقط با debug signing ساخته می‌شود (production signing نیست). formal review ثبت نشده است. SHAهای قدیمی‌تر (`c00d57b`، `afe428a`) تاریخی‌اند.
- **تفکیک SHAها:** کد/native آخرین‌بار روی `94b9c4c31b2c4b3c1df91991342e0c76b88a61b3` اعتبارسنجی شد (Flutter native push `50581226411` / pull_request `50581231094`، backend push `50581226423` / pull_request `50581231067`). کامیت docs-only `c817f06b0247136c4126a7bf9c0a5979d0d24873` فقط مستندات را عوض کرد و CI کامل روی آن سبز بود (Flutter native push `50594868740` / pull_request `50594873009` (۲/۲ job هرکدام)، backend push `50594868721` / pull_request `50594872998` (۵/۵ هرکدام)). هر کامیت docs بعدی SHA خودش را فقط در توضیح PR/کامنت‌های GitHub ثبت می‌کند (فایل نمی‌تواند SHA کامیت خودش را شامل شود).
