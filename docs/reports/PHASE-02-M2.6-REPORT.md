# گزارش Phase 02 — گام ششم: M2.6 (پروفایل کاربر و `/api/v1/me`)

> **وضعیت: تکمیل و ادغام‌شده در `main`** — PR #17 (squash، توسط مالک، 2026-12-16T03:36:11Z)؛ merge commit = `cd72e34763891e6f82f2e5ddcc59867047b8f759` (پایهٔ PR: `6e02819e8b5812b024b98ddabef420a5bf84b753`). CI پیش از ادغام و پس از ادغام در §7 جدا ثبت شده است. (متن قبلی «Draft/COMPLETE نیست» تاریخی و منسوخ بود.) Review رسمی GitHub ثبت نشد؛ بازبینی‌ها: عامل مستقل (§5.1) و بازبینی مستقل ناظر/مالک روی PR (§5.2) و تأیید ادغام توسط مالک.

## 1. دامنه (طبق `docs/prompts/PHASE-02-EXECUTION-M2.6.md`)
فقط Backend: `GET /api/v1/me` و `PATCH /api/v1/me`. **بدون migration** (ستون‌های پروفایل از Phase 02 M2.1 در `identity_users` موجودند). `DELETE /me` پیاده نشد (شکاف مستند، P-28).

## 2. ساخته‌شده
- `apps/identity/services/profile.py`: `read_profile` (فهرست بستهٔ خروجی؛ نقش‌ها از `rbac.active_role_codes`) و `update_profile` (یک تراکنش: قفل ردیف کاربر جاری، diff، نوشتن، رویداد audit strict؛ no-op ⇒ نه نوشتن و نه رویداد؛ حساب محدود/حذف‌شده ⇒ `AccountRestricted`؛ فیلد غیرمجاز ⇒ `ForbiddenField` در لایهٔ service نیز).
- `apps/identity/api`: `MeView`، `ProfileUpdateSerializer` (متن فقط‌رشته‌ای، trim، رد کاراکتر کنترلی، طول، `locale`/`timezone`، رد فیلد ناشناخته/فقط‌خواندنی با `details[].field`)، `ProfileSerializer`، مسیر `me`.
- Audit: رویداد `identity.profile.update` از پورت `apps.common.contracts.audit` (بدون import از `apps.audit`)، فقط `changed_fields` (کلید جدید allowlist با اعتبارسنج بستهٔ نام فیلدها؛ نه مقدار).

## 3. مدل تهدید
| تهدید | کنترل |
|---|---|
| IDOR | هیچ شناسه‌ای در URL/body/query/header خوانده نمی‌شود؛ `user_id` فقط از توکن احراز‌شده؛ تست با تلاش با شناسهٔ کاربر دیگر در هر چهار مسیر |
| Mass assignment | serializer صریح، رد هر کلید خارج از ۶ فیلد (از جمله `status`, `roles`, `is_staff`, `phone`, `country_code`, `avatar_file_id`, `id`)، و تکرار همان رد در service؛ یک کلید ممنوع کل درخواست را بی‌اثر می‌کند |
| افشای دادهٔ حساس | پاسخ فهرست بسته؛ بدون شمارهٔ خام/وضعیت/`is_staff` (P-26) |
| نشت PII به audit | فقط نام فیلد؛ تست dump جدول audit |
| حساب محدود | `403 account_restricted` (مسیر موجود auth) + بازبینی در service زیر قفل |
| دور زدن audit | رویداد موفق strict و هم‌تراکنش؛ شکست ثبت ⇒ تغییر rollback |

## 4. تصمیم‌های پیشنهادی (تأیید نشده؛ DECISIONS §2)
P-26 (بدون شمارهٔ خام در پاسخ)، P-27 (قواعد PATCH: سقف `bio`=1000، الگوی `locale`، `country_code` فقط‌خواندنی)، P-28 (`DELETE /me` پیاده نشد؛ OQ-LEGAL-PRIVACY)، P-29 (audit فقط نام فیلد). هیچ OQ/P تأییدنشده‌ای بسته نشد.

## 5. تست‌ها
تست‌های جدید: `tests/api/test_me_api.py` (401/403، شکل پاسخ، PATCH موفق/پاک‌کردن، ~۲۴ ورودی نامعتبر، ۱۶ فیلد فقط‌خواندنی/ناشناخته، IDOR، `DELETE`⇒405، audit بدون PII، no-op، OpenAPI)، `tests/integration/test_profile_service.py` (اتمیک بودن، rollback بیرونی، شکست audit، همزمانی، حساب محدود/حذف‌شده، تطابق فهرست فیلدها با allowlist audit)، به‌اضافهٔ مجموعهٔ قبلی. محلی (PostgreSQL 16.15/Redis): 613 PASS؛ ruff/format/mypy/import-linter (11)/`makemigrations --check`/`spectacular --fail-on-warn` سبز.

### 5.1 بازبینی مستقل (عامل جداگانه) و اصلاح‌ها
بدون یافتهٔ بحرانی (IDOR/mass-assignment/نشت/تراکنش audit تأیید شد). اصلاح‌شده: (۱) هزینهٔ ورودی بزرگ: بررسی طول پیش از پیمایش نویسه‌ها و رد `Content-Length` > ۱۶KiB با `413 payload_too_large` پیش از parse؛ اعتبارسنجی `timezone` با `ZoneInfo` (نه پیمایش دایرکتوری tzdata) و الگوی نام؛ (۲) نویسه‌های نامرئی/جعل: رد مقدار فقط‌شامل Cf/فاصله، کنترل‌های bidi (U+202A–202E، U+2066–2069)، U+2028/2029؛ ZWNJ فارسی مجاز می‌ماند؛ نرمال‌سازی NFC (شکل ترکیبی/تجزیه‌شده تغییر محسوب نمی‌شود)؛ (۳) `UserNotFound` ⇒ `401` نه 500؛ (۴) تست‌های ضعیف تقویت شد (schema OpenAPI واقعی، همزمانی با مقادیر متمایز و شمارش دقیق رویدادها، نام‌گذاری تست محدودیت حساب) و تست برای کلیدهای JSON تکراری، payload بزرگ، Cf/bidi افزوده شد.

### 5.2 مانع امنیتی بازبینی مالک/ناظر (کامنت PR #17 و Issue #13، 2026-12-16)

**یافته:** کنترل ۱۶KiB فقط `CONTENT_LENGTH` را می‌سنجید؛ هدر غایب/خالی صفر فرض می‌شد و `request.data` بدون سقف parse می‌شد (مسیر streaming/chunked/ASGI).

**اصلاح:** `_enforce_body_limit` در `apps/identity/api/views.py`: هدر فقط پیش‌بررسی سریع است؛ کنترل واقعی حداکثر `۱۶KiB + ۱` بایت را از stream می‌خواند و در عبور از سقف `413 payload_too_large` می‌دهد، پیش از ساخت serializer/service. بایت‌های محدودشده به DRF بازگردانده می‌شوند تا همان داده parse شود.

**تست‌های جدید (مسیر ASGI):** بدنهٔ بزرگ بدون Content-Length ⇒ 413 و serializer ساخته نمی‌شود، بدون تغییر داده/audit؛ بدنهٔ بزرگ با Content-Length کمتر از واقعی ⇒ 413؛ بدنهٔ کوچک بدون Content-Length همچنان ۲۰۰. تست Content-Length موجود حفظ شد. بررسی: سه تست جدید روی کد قبلی شکست می‌خورند و روی کد جدید می‌گذرند.

**محدودیت صادقانه:** در ASGI خود سرور/Django ممکن است بدنه را پیش از view دریافت کند؛ سقف سطح پراکسی/سرور (مثلاً `client_max_body_size`) لایهٔ تکمیلی deploy است و در این مرحله پیاده نشده.

**بررسی محلی (در آن کامیت):** ۶۱۶ تست PASS (PostgreSQL 16.15/Redis)؛ ruff، format، mypy، import-linter (11) سبز.

**مسیر WSGI (تولید: Gunicorn/WSGI طبق Dockerfile) — fail-closed و مستند:** در Django 5.2 درخواست WSGI بدون `CONTENT_LENGTH` (از جمله `Transfer-Encoding: chunked`) با stream به طول صفر روبه‌رو می‌شود؛ بدنه parse نمی‌شود ⇒ `400` (بدنهٔ خالی) و هیچ داده/audit تغییر نمی‌کند. با `Content-Length` کمتر از واقعی فقط همان تعداد بایت خوانده می‌شود (JSON ناقص ⇒ `400`) و هرگز بیش از آن parse نمی‌شود. **درخواست chunked/بدون Content-Length در WSGI پشتیبانی نمی‌شود و صریحاً رد می‌شود** (کلاینت‌های موبایل/ادمین باید `Content-Length` بفرستند؛ ابزارهای معمول HTTP چنین می‌کنند). تست‌های WSGI: `test_wsgi_*` در `tests/api/test_me_api.py`. اگر ASGI در استقرار فعال شود، سقف بدنه باید در پراکسی/سرور (مثلاً `client_max_body_size`) نیز اعمال شود؛ این تنظیم هنوز پیاده/پیکربندی نشده و بخشی از مرحلهٔ deploy است.

## 6. محدودیت‌ها و موارد باز
- `DELETE /me`، تغییر شمارهٔ تلفن، آواتار: خارج از M2.6 (P-28 / Phase 03).
- rate-limit مخصوص `/me` اضافه نشد (جدول API «پیشنهادی» است؛ زیرساخت عمومی احراز‌شده هنوز نیست).
- `bio` تا ۱۰۰۰ نویسه (پیشنهاد P-27)؛ سیاست محتوای آزاد (لینک/HTML) در این مرحله اعمال نمی‌شود و باید هنگام نمایش در کلاینت escape شود.

## 7. CI

**CI پیش از ادغام روی HEAD نهایی PR #17** — `5d45a6cc66ccfd26561ab0fe8ecf1dba7786139c`: push Run `49708325663` و pull_request Run `49708333422`، هر دو completed/success و هر پنج job (lint، test، docker، security، compose-smoke) موفق؛ ۶۱۹ تست محلی PASS.

**CI پس از ادغام** — روی `main` = `cd72e34763891e6f82f2e5ddcc59867047b8f759`: push Run `49711381479`، completed/success، هر پنج job موفق (lint، test، docker، security، compose-smoke).

**تاریخچهٔ CI شاخه (هر ردیف فقط به SHA خودش مربوط است؛ فقط سابقه):**
- `ddfb77a2fa287438b64582680e4d61faba30fe67` (رفع مانع بدنه، پیش از تست‌های WSGI): push `49700178785` / pull_request `49700184017`، ۵/۵ — ۶۱۶ تست.
- `3aae5ab7d9e905decf4a77d26435a6de213b3457` (فقط مستندات): push `49641893220` / pull_request `49641906057`، ۵/۵ — پیش از رفع مانع.
- `f3d7ccb6f331892c831200b997fc53a5eb0f7772` (کد پیش از رفع مانع): push `49641528992` / pull_request `49641543096`، ۵/۵ — 613 تست.
- `593e4ed` (پیش از اصلاح‌های بازبینی): push `49640964919` / pull_request `49640979938` ۵/۵.

هیچ CI/تست/review دیگری ادعا نمی‌شود. تصمیم‌های P-26..P-29 و OQ-LEGAL-PRIVACY (DELETE /me) همچنان تأییدنشده/باز هستند.
