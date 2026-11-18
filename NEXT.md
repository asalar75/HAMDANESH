# NEXT — دستورالعمل ادامهٔ پروژه

> این فایل مهم‌ترین مرجع ادامهٔ کار است. در ابتدای هر نشست بخوانید و پس از پایان هر مرحله به‌روز کنید.
> آخرین به‌روزرسانی: 2026-11-19 (پایان نگارش Phase 00، در انتظار تأیید مالک)

## 1. وضعیت فعلی

- **مرحلهٔ جاری:** Phase 00 — بررسی مخزن و مستندات پایه.
- **وضعیت:** مستندات نوشته شده و در شاخهٔ `hamdanesh-phase-00` قرار دارد؛ **منتظر بازبینی و تأیید مالک** (وضعیت Pull Request در گزارش نهایی آمده است).
- مخزن: `asalar75/HAMDANESH`؛ پیش از Phase 00 فقط یک کامیت با `README.md` تک‌خطی (`# HAMDANESH`) داشت.
- هیچ کد اجرایی، دیتابیس، سرور یا سرویس خارجی ایجاد نشده است.
- `main` تغییر نکرده است.

## 2. آخرین مرحلهٔ تکمیل‌شده

Phase 00: ۱۳ فایل مستند (README، CLAUDE، CHANGELOG، NEXT و ۹ فایل `docs/`). نتیجهٔ اعتبارسنجی در گزارش نهایی ثبت شده است. مرحلهٔ بعد فقط پس از تأیید صریح مالک آغاز می‌شود.

## 3. مشکلات و تصمیم‌های باز

پیش از شروع Phase 01 این‌ها باید تعیین یا صریحاً به بعد موکول شوند (جزئیات در `docs/DECISIONS.md`):

| اولویت | مورد | چرا برای Phase 01 مهم است |
|---|---|---|
| بالا | تأیید P-12 (مخزن واحد با `backend/ mobile/ admin/`) | ساختار پوشه‌ها |
| بالا | تأیید P-04 (Celery)، P-05 (نوع UUID)، P-02 (import-linter)، P-03 (drf-spectacular)، P-13 (CI) | ابزارهای پایه |
| بالا | OQ-02: دامنهٔ دقیق MVP | اولویت‌بندی Milestoneها |
| متوسط | OQ-HOST، OQ-04 | طراحی Docker/استقرار |
| متوسط | OQ-05 (ریال/تومان) | قرارداد پول در API/مدل |
| موازی | OQ-LEGAL* (بررسی حقوقی) | مانع شروع Phase 01 نیست؛ مانع انتشار و فعال‌سازی خدمات حساس است |
| بعداً | OQ-SMS، OQ-PSP، OQ-PUSH، OQ-RTC، OQ-AI، OQ-E2EE | با Adapter/Fake جلو می‌رویم |

## 4. مرحلهٔ بعد: Phase 01 — زیرساخت Backend، تنظیمات، Docker و دیتابیس

شاخه: `hamdanesh-phase-01` (از `main` پس از ادغام Phase 00، یا از شاخهٔ Phase 00 اگر مالک چنین دستور دهد).

### وظایف دقیق
1. **اسکلت Django** در `backend/`: پروژهٔ `config` با تنظیمات `base/dev/test/prod`، ASGI/WSGI، `apps/common`.
2. **ابزار کیفیت**: `pyproject.toml`، ruff (lint+format)، mypy تدریجی، pre-commit.
3. **Docker**: `deploy/docker/Dockerfile.backend`، `deploy/compose/compose.dev.yml` با `postgres`, `redis`, `minio` (S3-compatible محلی)، `.env.example` با مقادیر ساختگی.
4. **مدل پایه** (UUID، `created_at`, `updated_at`)، مهاجرت اول فعال‌کنندهٔ `pgcrypto/pg_trgm/btree_gist`.
5. **پایهٔ API**: DRF، OpenAPI (drf-spectacular)، قالب خطا و صفحه‌بندی طبق `docs/API.md`، `X-Request-ID`، endpointهای `health/live` و `health/ready`.
6. **Idempotency و outbox**: مدل‌های `common_idempotency_keys` و `common_outbox_events` + سرویس/دکوراتور و تست‌ها.
7. **CI** (GitHub Actions): lint، تست با PostgreSQL/Redis، `gitleaks`، `pip-audit`، build Docker.
8. **مستندات**: به‌روزرسانی `README.md` (راه‌اندازی محلی)، `docs/DEPLOYMENT.md` (بخش محلی)، `docs/TESTING.md`، `CHANGELOG.md`، `docs/DECISIONS.md`.
9. نسخه‌های Python/Django/PostgreSQL/Redis: **در همان زمان با بررسی نسخه‌های پشتیبانی‌شدهٔ روز** انتخاب و در `DECISIONS.md` ثبت شود (در Phase 00 عمداً عدد قطعی ثبت نشده).

### فایل‌هایی که باید ایجاد شوند
`backend/manage.py`, `backend/config/**`, `backend/apps/common/**`, `backend/pyproject.toml`, `backend/Dockerfile` (یا `deploy/docker/Dockerfile.backend`)، `deploy/compose/compose.dev.yml`, `.env.example`, `.gitignore`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `backend/tests/**`.

### فایل‌هایی که باید اصلاح شوند
`README.md`, `CHANGELOG.md`, `NEXT.md`, `docs/DEPLOYMENT.md`, `docs/TESTING.md`, `docs/DECISIONS.md`, `docs/ROADMAP.md` (در صورت تغییر برنامه).

### تست‌های موردنیاز
- واحد: قالب خطا، صفحه‌بندی cursor، دکوراتور Idempotency (کلید جدید/تکراری/بدنهٔ متفاوت/همزمان).
- یکپارچگی: مهاجرت از صفر روی PostgreSQL واقعی؛ outbox (ثبت در همان تراکنش، انتشار، retry).
- API: `/health/live` و `/ready`، `X-Request-ID`، تطبیق با OpenAPI.
- CI: اجرای کامل pipeline سبز؛ اسکن راز بدون یافته.

### معیارهای پذیرش
1. `docker compose up` سرویس‌ها را بالا می‌آورد و `/api/v1/health/ready` سالم است.
2. همهٔ تست‌ها در CI سبزند و مهاجرت‌ها از صفر اجرا می‌شوند.
3. هیچ راز یا `.env` واقعی در مخزن نیست.
4. OpenAPI تولید می‌شود و قالب خطا/صفحه‌بندی با `docs/API.md` یکسان است.
5. مرز ماژول‌ها قابل بررسی خودکار است (اگر P-02 تأیید شود).
6. مستندات به‌روز و بدون تناقض.

### شرایط پایان Phase 01
تمام معیارهای بالا + PR باز و بازبینی‌شده + گزارش نهایی ۱۰بندی + **توقف و انتظار برای تأیید مالک**؛ سپس `NEXT.md` برای Phase 02 به‌روز شود.

## 5. محدودیت‌های ثابت (همیشه)

بدون حذف/بازنویسی تاریخچه؛ بدون تغییر `main` بدون تأیید؛ بدون راز در مخزن؛ بدون فعال‌سازی سرویس پولی/خارجی بدون تأیید؛ بدون ادعای قانونی قطعی بدون منبع معتبر؛ فناوری‌ها بدون تأیید تغییر نمی‌کنند. جزئیات: `CLAUDE.md`.

## 6. جدول فازها (خلاصه)

| فاز | وضعیت |
|---|---|
| 00 بررسی و مستندات | نوشته‌شده؛ در انتظار تأیید |
| 01 زیرساخت Backend | برنامه‌ریزی‌شده (بخش 4) |
| 02 تا 12 | طبق `docs/ROADMAP.md` |
