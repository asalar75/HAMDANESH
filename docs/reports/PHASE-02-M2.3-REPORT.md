# گزارش Phase 02 — گام دوم: M2.3 (نشست و چرخش توکن)

شاخه: `hamdanesh-phase-02-m2.3` (merge از `main` `5c0d04e` انجام شد، بدون force) · مجوز: `docs/prompts/PHASE-02-EXECUTION-M2.3.md` · P-06 در `docs/DECISIONS.md` Approved (commit `bc5f73f`). **Phase 02 COMPLETE نیست**؛ فقط M2.3. ادغام فقط با مالک.

## 1. محدودهٔ انجام‌شده
- `identity_sessions` + جدول افزودهٔ `identity_refresh_token_history` (migration `identity.0002`، reversible؛ apply/rollback/apply روی PostgreSQL تأیید شد).
- Access JWT، refresh opaque، rotation اتمیک، تشخیص replay، احراز Bearer در DRF، OTP verify (صدور نشست)، refresh، logout، فهرست/ابطال نشست‌ها، OpenAPI (با scheme `bearerAuth`).
- وابستگی جدید: **PyJWT 2.15.1** (بدون وابستگی تراگذر؛ lockfileها با `compile.sh` و uv پین‌شده بازتولید شدند؛ فقط ردیف pyjwt افزوده شد). `pip-audit` روی `dev.lock`: «No known vulnerabilities found». گزینهٔ جایگزین (نوشتن JWT دستی) عمداً رد شد: کتابخانهٔ استاندارد/بازبینی‌شده امن‌تر است.

## 2. تصمیم‌های پیاده‌سازی (در چارچوب P-06)
- **JWT:** `alg` فقط `HS256` (allowlist ثابت در settings؛ `alg` هدر هرگز مرجع نیست؛ `none`/HS384/HS512 رد می‌شوند)؛ هدر `kid`؛ claimها `sub,sid,iat,exp,iss,aud,jti` همه الزامی و نوع‌بررسی‌شده (UUID رشته‌ای)؛ `iss=hamdanesh`، `aud=hamdanesh-api`؛ عمر 900 ثانیه (`ACCESS_TOKEN_TTL_SECONDS`، قابل‌تنظیم).
- **کلید:** `JWT_SIGNING_KEY` اختصاصی (جدا از `SECRET_KEY` و `OTP_HMAC_KEY`)؛ production: اجباری، ≥32 نویسه، متفاوت از آن دو، `JWT_KEY_ID` با الگوی `[A-Za-z0-9_-]{1,32}`؛ چرخش کلید: `JWT_PREVIOUS_KEYS="kid:key,…"` (فقط verify، هر کدام ≥32 نویسه و kid متمایز). dev/test فقط مقدار ساختگی. هیچ کلید واقعی در Git نیست.
- **Refresh:** `secrets.token_urlsafe(48)`؛ فقط SHA-256 در DB؛ توکن خام هرگز در DB/log/exception/خطای API نمی‌آید (تست: dump کامل جدول‌ها و caplog).
- **Rotation:** یک تراکنش با `SELECT … FOR UPDATE` روی نشست؛ توکن جاری → به تاریخچه می‌رود، توکن جدید نصب می‌شود. توکنی غیرجاری که در تاریخچه است ⇒ replay ⇒ ابطال نشست (`refresh_reuse`) و log ساخت‌یافتهٔ `security_event kind=refresh_reuse_detected` (بدون توکن).
- **تحلیل طراحی DB (الزامی دستور):** `previous_refresh_hash` فقط یک نسل را نگه می‌دارد؛ توکن ≥2 نسل قدیمی‌تر مثل ناشناخته رد می‌شد و **تشخیص replay کامل نبود**. جدول `identity_refresh_token_history` (یک ردیف به‌ازای هر توکن مصرف‌شده) افزوده شد؛ ستون `previous_refresh_hash` طبق مستند نگه داشته و پر می‌شود. تست: replay توکن نسل سوم پس از ۳ چرخش.
- **همزمانی:** دو/چند refresh با یک توکن: دقیقاً یکی موفق؛ بازنده‌ها replay هستند ⇒ کل نشست ابطال می‌شود، پس توکن برندهٔ جدید هم مرده است؛ هیچ‌وقت دو توکن زندهٔ معتبر نمی‌ماند (12 thread و 5 دور 2-thread). **هزینه:** کلاینتی که refresh را دوبار همزمان بفرستد بیرون می‌افتد؛ این سخت‌گیری عمدی P-06 است.
- **ابطال access:** ادعای stateless نشده؛ هر درخواست احرازشده ردیف نشست (revoked/expired/تطابق `sub`↔کاربر) و وضعیت کاربر را هم می‌خواند (یک lookup ایندکس‌دار) ⇒ logout/ابطال/replay فوراً access را می‌کشد. تابع `authenticate_access_token` برای ticket آیندهٔ WebSocket قابل‌استفادهٔ مجدد است (خود ticket ساخته نشد).
- **طول عمر نشست:** `REFRESH_TOKEN_TTL_SECONDS` پیش‌فرض 30 روز، **مطلق** (rotation تمدیدش نمی‌کند). **به‌روزرسانی:** ۳۰ روز مطلق با کامنت مالک روی PR #6 (2026-12-13) قطعی شد (`docs/DECISIONS.md` M2.3-D1)؛ Access Token هم به سقف نشست محدود می‌شود (`exp ≤ expires_at`).
- **کاربر restricted:** refresh ⇒ نشست ابطال و 403 `account_restricted`؛ access ⇒ 403. **`deactivated`:** طبق مصوبهٔ مالک (M2.3-D2) مثل suspended/banned است: ورود OTP ⇒ 403 و بدون نشست؛ refresh ⇒ 403 و نشست revoke؛ Access JWT ⇒ 403 و نشست revoke (فعال‌سازی مجدد حساب نشست revoke‌شده را زنده نمی‌کند).
- **OTP verify → نشست:** پس از verify موفق دقیقاً یک نشست؛ OTP ناموفق/تکراری نشست نمی‌سازد. verify شمارندهٔ تلاش را جداگانه commit می‌کند، پس با ساخت نشست در یک تراکنش واحد نمی‌گنجد؛ crash بین این دو ⇒ چالش مصرف‌شده و بدون نشست (کاربر کد جدید می‌گیرد).

## 3. API (جزئیات در `docs/API.md` §3 و OpenAPI)
`POST /api/v1/auth/otp/verify` (200؛ 400 `otp_invalid`؛ 429 `otp_attempts_exceeded`؛ 403 `account_restricted`)، `POST /auth/token/refresh` (200؛ 401 `invalid_refresh_token`؛ 403)، `POST /auth/logout` (204)، `GET /auth/sessions` (فقط نشست‌های فعال خود کاربر؛ `is_current`؛ بدون hash/توکن)، `DELETE /auth/sessions/{id}` (204؛ نشست دیگران/ناموجود ⇒ 404 بدون تمایز). `user.roles` = `[]` تا RBAC (M2.4)؛ فیلد `device` پذیرفته ولی نادیده گرفته می‌شود (`identity_devices` پیاده نشده؛ `device_id` بدون FK). `spectacular --fail-on-warn` rc=0؛ `currency` در schema نیست.

## 4. تست‌ها و شواهد
- تست‌های جدید: 94 (کل 176 ← 270؛ 83 تا پیش از کامنت مالک، 11 خالص پس از آن): unit (JWT: valid/expired/امضا/iss/aud/alg none/HS384-512/claim ناقص/نوع نامعتبر/kid/چرخش کلید/ TTL)، integration (نشست، rotation، replay چندنسلی، همزمانی، انقضا/ابطال، restricted، عدم نشت توکن، IDOR، یکتایی hash)، API (جریان کامل HTTP، 401/403/404، `WWW-Authenticate`، logout، IDOR بین دو کاربر، OpenAPI)، settings production (کلید اجباری/ضعیف/مشترک، kid، previous keys).
- **محلی** (PostgreSQL 16.15، Redis 7.0.15 — نه نسخه‌های CI): 270 passed (در اجرای اولیه پیش از کامنت مالک: 259)؛ ruff، mypy (85 فایل)، import-linter (5/0)، `makemigrations --check`، spectacular، pip-audit موفق.
- **Mutation محلی** (هر کدام باید fail ایجاد کند، کرد): حذف قفل ردیف (1 fail؛ تست همزمانی)، حذف تاریخچهٔ hash (5)، حذف بررسی نشست در احراز (6)، پذیرش الگوریتم دلخواه JWT (2)، ابطال نشست بدون فیلتر کاربر/IDOR (2)، چاپ توکن خام در log (1)، عدم revoke در replay (6).
- **CI:** بخش 7.

## 5. محدودیت‌ها، ریسک‌ها، موارد باز
- رویداد امنیتی فعلاً log ساخت‌یافته است؛ جدول `audit_security_events` متعلق به M2.5 است و ساخته نشد.
- `JWT_PREVIOUS_KEYS` و `kid` پیاده‌اند ولی روال عملیاتی چرخش (زمان‌بندی، حذف کلید قدیمی پس از ≥ عمر access token) در سند استقرار هنوز نوشته نشده.
- پاک‌سازی نشست‌های منقضی/تاریخچهٔ آن‌ها (job نگهداری) پیاده نشد؛ رشد جدول تاریخچه با تعداد rotationها خطی است.
- IP کلاینت `REMOTE_ADDR` است (تصمیم پراکسی همچنان باز).
- gateها: P-01/P-16 پیش از M2.7، P-15 پیش از M2.8، OQ-SMS پیش از OTP واقعی؛ P-17 و OQها باز. M2.4–M2.8 شروع نشده؛ `main` تغییر نکرد.

## 6. تغییر فایل‌ها (خلاصه)
مدل/سرویس/API در `backend/apps/identity/**`؛ `config/settings/{base,dev,test,prod}.py`؛ `pyproject.toml` و `requirements/{prod,dev}.lock` (pyjwt)؛ `.env.example`؛ تست‌های unit/integration/api؛ `docs/{API,DATABASE}.md`، `NEXT.md`، `README.md`، `CHANGELOG.md`.

## 7. CI
- Run 49125628573 روی `80aa69f` (کد M2.3): lint/test/docker/compose-smoke `success` ولی **`security` شکست خورد**: gitleaks (generic-api-key، محتوای redact) یک رشتهٔ ساختگی کلید در `backend/tests/unit/test_tokens.py:128` را false-positive گرفت. اصلاح: رشته با مقدار ساختگی ساده جایگزین شد و چون اسکن کل تاریخچه را می‌بیند، یک fingerprint دقیق در `.gitleaksignore` ثبت شد (commit:file:rule:line)؛ قاعدهٔ gitleaks یا CI ضعیف نشد، تاریخچه بازنویسی نشد. gitleaks 8.30.1 با همان sha256 پین‌شده محلی نیز دانلود و تأیید شد (قبل: 1 یافته؛ بعد: no leaks found).
- Run 49159814531 روی `ecc7572` (push؛ **اجرای قبلی، پیش از تصمیم مالک؛ شواهد نهایی نیست**): هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`؛ test: PostgreSQL 17.12 با **259 passed**؛ gitleaks «no leaks found». 

- Run 49162181149 (pull_request) و 49162174708 (push) روی `c9ee2a8e7dc5b9e1c7fbe8b2815a25a5cbb77a30` (کد/تست پس از تصمیم‌های M2.3-D1/D2): هر پنج job `success`، **270 passed** (PostgreSQL 17.12). **اجرای قبلی؛ آخرین شواهد نیست.**
- Run 49162792204 (pull_request) و 49162785513 (push) روی `eb120d692c8c8edfde191d6adcd701174c4eb4e8`: هر پنج job `success`، 270 passed. **اجرای قبلی؛ آخرین شواهد نیست.** (Run 49163225585/49163219207 روی `2e6a692` هم موفق بود؛ مستنداتی.)
- **آخرین اعتبارسنجی CI (HEAD `0fad33b60bdd06c48dbb56e41e2732eb1181bc06`):** Run **49163422853** (pull_request) و 49163417397 (push)؛ هر پنج job (`lint`، `compose-smoke`، `test`، `security`، `docker`) `success`؛ job تست: `collected 270 items`، **270 passed, 1 warning** (هشدار `InsecureKeyLengthWarning` از PyJWT در تست الگوریتم HS512 با کلید تست ۴۹ بایتی؛ عمداً در تست «الگوریتم‌های غیر allowlist» و بی‌اثر بر production). کد از `c9ee2a8` تغییر نکرده.
- کامیت‌های بعدی (در صورت وجود) فقط مستنداتی‌اند و Run آن‌ها بازاعتبارسنجی کد نیست؛ در توضیح PR و کامنت‌های آن SHA/Run همان کامیت گزارش می‌شود. وضعیت PR #6: باز، ادغام‌نشده؛ Phase 02 COMPLETE نیست.

## ضمیمه — اصلاح پس از کامنت مالک (2026-12-13)
تغییرات: `RESTRICTED` شامل `deactivated`؛ مسیر `_login_user` در otp؛ revoke نشست هنگام رد Access JWT محدود؛ `issue_access_token(not_after=)` برای سقف exp. تست‌های افزوده/اصلاح‌شده: عمر پیش‌فرض ۳۰ روز، رد rotation پس از مهلت مطلق (حتی پس از یک rotation قبلی)، عدم تمدید با rotation، سقف exp، و deactivated برای OTP/refresh/Access (سرویس و API). تست قدیمیِ «deactivated مجاز» حذف و جایگزین شد (رفتار طبق مصوبه عوض شده، نه سست‌سازی). نتیجهٔ محلی: ۲۷۰ تست پاس؛ ruff/format/mypy/import-linter سبز؛ mutation (حذف deactivated از RESTRICTED/otp) ⇒ ۷ تست fail؛ mutation (حذف سقف exp) ⇒ ۱ تست fail. نتیجهٔ CI در PR ثبت می‌شود.
