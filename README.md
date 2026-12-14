# HAMDANESH — هم‌دانش

پلتفرم جامع ایرانی برای **مشاوره تخصصی آنلاین** و **شبکه اجتماعی حرفه‌ای**. کاربران می‌توانند متخصصان معتبر را پیدا کنند، مشاوره (متنی، صوتی، تصویری) بگیرند، سؤال بپرسند، محتوای تخصصی منتشر کنند و متخصصان از دانش خود درآمد کسب کنند.

حوزه‌ها: پزشکی، روان‌شناسی، حقوق، تحصیل، مهندسی، کشاورزی، فناوری، صنعت، تصفیه آب، کسب‌وکار، مالی، هنر، ورزش، خودرو، مهاجرت و سایر تخصص‌ها.

> **وضعیت فعلی (2026-12-13):** Phase 00 (مستندات پایه، D-18 تا D-23) ادغام شده است. **Phase 02** گام اول (M2.1/M2.2: `apps/identity`، OTP با Fake adapter) در PR #5 ادغام شده است؛ M2.3 (نشست و توکن) روی شاخهٔ `hamdanesh-phase-02-m2.3` در PR جداگانه در انتظار بازبینی مالک است (ادغام نشده؛ Phase 02 COMPLETE نیست). **Phase 01** (زیرساخت Backend: Django/DRF، `apps/common`، Docker/Compose، CI) **COMPLETE و در `main` ادغام شده است** (PR #2، Squash، commit `a1a89805`، 2026-12-13). بنابراین کد اجرایی Backend، migrationها و Compose توسعه اکنون در `main` هستند؛ هیچ ماژول دامنه (Phase 02 به بعد) ساخته نشده است. (توضیح قبلی «فقط مستندات؛ بدون کد» مربوط به Phase 00 بود و تاریخی است.)
> برای ادامهٔ کار، ابتدا [`NEXT.md`](NEXT.md) را بخوانید.

## تصمیم‌های قطعی

| موضوع | تصمیم |
|---|---|
| نام محصول | HamDanesh / هم‌دانش |
| زبان اولیه / رابط | فارسی / RTL |
| پلتفرم | Android و iOS (موبایل)، پنل مدیریت وب |
| بازار اولیه | ایران (معماری آمادهٔ توسعهٔ بین‌المللی) |
| روش توسعه | MVP کم‌هزینه و مرحله‌ای |
| واحد پول (D-19) | تومان (عدد صحیح؛ فیلدها با پسوند `_toman`)؛ تبدیل ریال فقط در Adapter درگاه |
| اعلان‌ها (D-21) | در MVP فقط Inbox درون‌برنامه‌ای؛ Push/SMS پس از MVP |
| معماری | Modular Monolith |

## محدودهٔ MVP (D-18)

**در نسخهٔ اول:** ثبت‌نام و ورود · پروفایل کاربران و متخصصان · ثبت مدارک و اعتبارسنجی متخصصان · دسته‌بندی تخصص‌ها و جستجوی متخصص · درخواست مشاوره · رزرو و مدیریت زمان · چت متنی · پرداخت آنلاین · کیف پول و تراکنش‌های مالی · پنل مدیریتی ضروری (کاربران، متخصصان، مدارک، مشاوره‌ها، مالی).

**پس از MVP (حذف نشده؛ فازهای بعد):** شبکه اجتماعی و پست · انجمن و پرسش‌وپاسخ · امتیاز و نظر عمومی · دوره و وبینار · بازار پروژه‌های تخصصی (D-20) · هوش مصنوعی · خدمات سازمانی · تماس صوتی/تصویری · Push و SMS اعلان (D-21) · تبلیغات و درآمدزایی پیشرفته.

جزئیات: [`docs/SRS.md`](docs/SRS.md) §1.1 و [`docs/ROADMAP.md`](docs/ROADMAP.md).

## فناوری‌ها

پایه (تعیین‌شده توسط مالک؛ بدون اجازهٔ او تغییر نمی‌کنند): Flutter · Python + Django REST Framework · PostgreSQL · Redis · React/Next.js (پنل مدیریت) · OpenAPI/Swagger · Docker · Django Channels/WebSocket · S3-compatible storage · Pytest · Git/GitHub

تأییدشدهٔ مالک (2026-11-19): `import-linter` برای مرز ماژول‌ها (P-02) · `drf-spectacular` برای OpenAPI (P-03) · Celery با Redis برای کارهای پس‌زمینه (P-04) · UUIDv4 (P-05/D-22) · monorepo با `backend/ mobile/ admin/ deploy/ docs/` (P-12) · GitHub Actions + `gitleaks` + `pip-audit` (P-13).

## فهرست مستندات

| فایل | محتوا |
|---|---|
| [`NEXT.md`](NEXT.md) | **دستورالعمل ادامهٔ پروژه**: وضعیت، مرحلهٔ بعد، وظایف، معیارهای پذیرش |
| [`CLAUDE.md`](CLAUDE.md) | قواعد کار برای دستیار هوش مصنوعی و توسعه‌دهندگان |
| [`CHANGELOG.md`](CHANGELOG.md) | تاریخچهٔ تغییرات |
| [`docs/SRS.md`](docs/SRS.md) | نیازمندی‌ها، نقش‌ها، سناریوها، گردش‌کارها، معیارهای پذیرش |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | معماری Modular Monolith، ماژول‌ها، Backend/Mobile/Admin |
| [`docs/DATABASE.md`](docs/DATABASE.md) | طراحی جداول، کلیدها، محدودیت‌ها، ایندکس‌ها |
| [`docs/API.md`](docs/API.md) | استانداردهای API و نمونه endpointها |
| [`docs/SECURITY.md`](docs/SECURITY.md) | امنیت، حریم خصوصی، حفاظت مدارک |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | فازها و Milestoneها |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | تصمیم‌های قطعی، پیشنهادی و سؤالات حل‌نشده |
| [`docs/TESTING.md`](docs/TESTING.md) | راهبرد تست |
| [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) | معماری استقرار + راهنمای Compose/CI توسعهٔ Phase 01 (بدون سرور تولیدی) |

دستورهای مالک و بازبینی‌ها در `docs/prompts/` نگهداری می‌شوند؛ این‌ها **سند محصولی نیستند** و فقط سابقهٔ دستورها هستند.

## اصول غیرقابل مذاکره

- تاریخ‌ها در دیتابیس **UTC**؛ نمایش شمسی فقط در رابط کاربری.
- شناسه‌ها **UUIDv4** (D-22).
- دسترسی‌ها مبتنی بر **RBAC**.
- تراکنش‌های مالی **قابل حسابرسی و غیرقابل حذف** (فقط append).
- پرداخت و رزرو با **Idempotency**.
- مدارک هویتی و تخصصی **خصوصی**.
- حوزه‌های مقررات‌گذاری‌شده (پزشکی، حقوقی، روان‌شناسی و ...) نیازمند کنترل صلاحیت و بررسی حقوقی‌اند؛ هیچ الزام قانونی بدون منبع معتبر قطعی اعلام نمی‌شود.
- هیچ رمز، کلید API یا اطلاعات محرمانه‌ای در مخزن قرار نمی‌گیرد.

## شروع

> **وضعیت Phase 01 (2026-12-13): COMPLETE و ادغام‌شده در `main`** (PR #2 (Squash، 2026-12-13T07:52:29Z)، commit ادغام `a1a89805f3e0ca2892805ac9d5fce9f888bf55c5`؛ CI push روی commit ادغام: Run 49084063697 `success`؛ شاخهٔ `hamdanesh-phase-01` برای سابقه نگه داشته شده). **Phase 02 (به‌روزرسانی): گام اول M2.1/M2.2 در PR #5 باز است؛ بقیهٔ milestoneها شروع نشده.** [تاریخی: در لحظهٔ ادغام Phase 01 این بند «Phase 02 شروع نشده» بود.] کد پایه (Django، `apps/common`، Docker/Compose، CI) در `main` است؛ CI (پنج job: lint، test، docker، security، compose-smoke) روی کد `92d1552` سبز شد (Run 48946174733) و همهٔ معیارهای اجباری PASS گزارش شده‌اند. P-17 و OQها باز هستند. جزئیات: [`docs/reports/PHASE-01-REPORT.md`](docs/reports/PHASE-01-REPORT.md) و [`docs/qa/PHASE-01-ENV-CHECKLIST.md`](docs/qa/PHASE-01-ENV-CHECKLIST.md).

### راه‌اندازی محلی (اعتبارسنجی‌شده در CI؛ نیازمند Docker)
```bash
cp .env.example .env                       # مقادیر ساختگی؛ .env هرگز commit نمی‌شود
docker compose --env-file .env -f deploy/compose/compose.dev.yml up --build
curl http://localhost:8000/api/v1/health/ready
```
بدون Docker: PostgreSQL و Redis محلی + `cd backend && pip install --require-hashes -r requirements/dev.lock && python manage.py migrate && pytest` (با `DATABASE_URL`/`REDIS_URL` در `.env.example`).

نسخه‌های ابزار و وضعیت تأیید آن‌ها: `docs/DECISIONS.md` §1.2 (V-01..V-04).
