# NEXT — دستورالعمل ادامهٔ پروژه

> این فایل مهم‌ترین مرجع ادامهٔ کار است. در ابتدای هر نشست بخوانید و پس از پایان هر مرحله به‌روز کنید.
> آخرین به‌روزرسانی: 2026-12-13 (Phase 01 COMPLETE و ادغام‌شده در `main`؛ Phase 02 هنوز شروع نشده). به‌روزرسانی قبلی: 2026-11-19 (FINAL PHASE 00).

## 1. وضعیت فعلی

- **مرحلهٔ جاری (به‌روزرسانی 2026-12-13): Phase 01 — COMPLETE و ادغام‌شده در `main`** (PR #2 (Squash، 2026-12-13T07:52:29Z)، commit ادغام `a1a89805f3e0ca2892805ac9d5fce9f888bf55c5`؛ CI push روی commit ادغام: Run 49084063697 `success`، که غیر از اعتبارسنجی کد است). شاخهٔ `hamdanesh-phase-01` برای سابقه نگه داشته شده. **Phase 02: مرحلهٔ بعدی پیشنهادی، هنوز شروع نشده و نیازمند دستور صریح مالک.** مصوبات P-18..P-22 اجرا شد؛ CI پنج‌jobی (lint، test، docker، security، compose-smoke) روی کد `92d1552` سبز است (Run 48946174733)؛ همهٔ معیارهای اجباری PASS؛ مبنای اعتبارسنجی کد: `92d1552` / Run 48946174733؛ P-17 و OQها باز و حل‌نشده‌اند. جزئیات: `docs/reports/PHASE-01-REPORT.md` و `docs/qa/PHASE-01-ENV-CHECKLIST.md`. (وضعیت قبلی 2026-11-20 «در حال انجام» بود؛ متن قدیمی زیر دربارهٔ Phase 00 تاریخی است.)
- **[تاریخی] مرحلهٔ جاری قبلی (2026-11-19):** Phase 00 — منتظر تأیید مالک بود؛ PR #1 ادغام شد (`main` = `5a5cc53`).
- **تصمیم‌های قطعی:** D-18 (محدودهٔ MVP)، D-19 (تومان، پسوند `_toman`)، D-20 (بازار پروژه‌ها در MVP نیست)، D-21 (اعلان MVP فقط Inbox درون‌برنامه‌ای)، D-22 (شناسه‌ها UUIDv4)، D-23 (حذف موقت ستون `currency` از ۱۱ جدول MVP؛ ۷ جدول آینده و OQ-09 خارج از این تصمیم‌اند؛ `IRT` تأییدنشده) — در `docs/DECISIONS.md`.
- **تصمیم‌های فنی تأییدشده (2026-11-19):** P-02، P-03، P-04، P-05، P-12، P-13 (بخش 3.3).
- مخزن: `asalar75/HAMDANESH`؛ [تاریخی: پیش از ادغام Phase 01، `main` = `5a5cc53` و فقط Phase 00 بود.] اکنون `main` شامل Phase 01 ادغام‌شده (`a1a8980`) است: کد اجرایی Backend، migrationهای دیتابیس (فقط جدول‌های `common`) و Compose/CI توسعه وجود دارد؛ هیچ سرویس خارجی/پولی ایجاد نشده و هیچ ماژول دامنه ساخته نشده است. (جملهٔ قبلی «هیچ کد اجرایی، دیتابیس، سرور...» مربوط به Phase 00 بود و تاریخی است.)
- **Phase 01 اجرا شده است (شاخهٔ `hamdanesh-phase-01`)؛ [وضعیت 2026-12-13 بالا: ادغام‌شده در `main`].** (جملهٔ قبلی 2026-11-20: «آماده است ولی اجرا نشده».)

## 2. آخرین مرحلهٔ تکمیل‌شده

Phase 00 (ادغام‌شده): ۱۳ فایل مستند (README، CLAUDE، CHANGELOG، NEXT و ۹ فایل `docs/`) به‌همراه `docs/reports/PHASE-00-REPORT.md`؛ در آن زمان تست محصولی نبود (کدی نوشته نشده بود — [تاریخی]). **Phase 01** روی `hamdanesh-phase-01` پیاده و اعتبارسنجی شده و در انتظار بازبینی مالک است (CI Run 48946174733 روی `92d1552`؛ `docs/reports/PHASE-01-REPORT.md`).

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

سایر پیشنهادها (P-01، P-06 تا P-11، P-14 تا P-17) همچنان «پیشنهادی»‌اند و دستیار آن‌ها را تأیید نمی‌کند؛ P-17 (مرز فاز 05/06) پیش از آغاز Phase 05 تأیید شود.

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

## 4. مرحلهٔ بعد: Phase 01 — زیرساخت Backend، تنظیمات، Docker و دیتابیس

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
| 00 بررسی و مستندات | اصلاح نهایی طبق D-18 تا D-23؛ در انتظار تأیید | ✔ |
| 01 زیرساخت Backend | برنامه‌ریزی‌شده (بخش 4)؛ آماده؛ منتظر دستور صریح مالک | ✔ |
| 02 تا 06 | طبق `docs/ROADMAP.md` | ✔ |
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
