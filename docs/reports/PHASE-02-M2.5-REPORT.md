# گزارش Phase 02 — گام پنجم: M2.5 (audit پایه)

> وضعیت: **تکمیل و ادغام‌شده**؛ PR #11 با squash در 2026-12-15 ادغام شد. commit نهایی `2762c21ca305fba032604e40861f0a5190cb2410`؛ CI پس از ادغام Run `49515260728` هر ۵ job موفق است. شناسه‌های CI پیش از ادغام و تاریخچه در §8 حفظ شده‌اند.

## 1. دامنه
ماژول `backend/apps/audit` با سه جدول، سرویس ثبت رویداد با اعتبارسنجی، و سیم‌کشی رویدادهای حساس RBAC و Identity. بدون endpoint، viewer، export و بدون اعمال blocklist در مسیر ورود.

## 2. مدل تهدید (خلاصه)
| تهدید | کنترل |
|---|---|
| دستکاری/حذف سابقه | trigger رد UPDATE/DELETE روی `audit_events`؛ `audit_security_events` فقط یک‌بار resolve |
| نشت OTP/توکن/تلفن/PAN/ایمیل/نام/نشانی به لاگ حسابرسی | **allowlist واقعی (M2.5-R1)**: فقط کلیدهای ثبت‌شده در `FIELDS` پذیرفته می‌شوند و هر کلید نوع مقدار خودش را دارد (enum بسته، UUID، شمارندهٔ ۰..۱۰۰۰ یا یکی از کدهای واقعی/رزروشدهٔ کاتالوگ نقش‌ها یا `invalid`؛ مقدار ناشناخته‌ٔ `role` مثل `ali` رد/به `invalid` تبدیل می‌شود — M2.5-R3)؛ **متن آزاد اصلاً پذیرفته نمی‌شود**؛ خطا هرگز مقدار را بازتاب نمی‌دهد |
| ورودی خصمانه برای سرکوب رویداد denied | `role_code`/`action` نامعتبر به `invalid` تبدیل می‌شود؛ ثبت denied best-effort است و خطای اصلی را نمی‌پوشاند |
| تغییر ممتاز بدون ردپا | رویداد success به‌صورت strict در همان تراکنش؛ شکست ثبت ⇒ rollback عملیات |
| پر شدن رویداد در ماه بدون پارتیشن | درج در پارتیشن `default` ادامه می‌یابد و شکست نمی‌خورد؛ ایجاد پارتیشن برای ماهی که در default ردیف دارد **fail-closed رد می‌شود**؛ هیچ انتقال/حذفی خودکار انجام نمی‌شود و رسیدگی فقط با فرایند نگهداری privileged خارج از برنامه ممکن است |
| لاگ‌جعلی | مقادیر `_event` تک‌خطی و کوتاه می‌شوند |

## 3. Schema
`audit_events` (PK `(id, occurred_at)`، پارتیشن RANGE ماهانه بر مبنای UTC، CHECK outcome، ۳ ایندکس طبق DATABASE §22)، `audit_security_events` (CHECK severity/kind/جفت resolved، ۲ ایندکس)، `audit_blocklist` (UQ `(kind,value_hash)`، فقط HMAC-SHA256 با کلید `OTP_HMAC_KEY` و دامنهٔ جداگانه). مهاجرت `audit.0001_audit_tables` (CreateModel + RunSQL برگشت‌پذیر).

## 4. پارتیشن‌بندی
تابع SQL `audit_ensure_partition(date)` (با `pg_advisory_xact_lock`) پارتیشن `audit_events_yYYYYmMM` را می‌سازد و attach می‌کند. **هیچ ردیفی جابه‌جا یا حذف نمی‌شود و trigger هیچ استثنایی ندارد (M2.5-R2)**: اگر رویدادهای همان ماه قبلاً در پارتیشن default افتاده باشند، ساخت آن ماه با خطای صریح رد می‌شود و رسیدگی نیاز به نگهداری privileged خارج از برنامه دارد (محدودیت آگاهانه). مهاجرت ماه جاری و ۳ ماه بعد را می‌سازد؛ `manage.py ensure_audit_partitions --months-ahead N` idempotent است. **زمان‌بندی اجرای دوره‌ای بخشی از M2.5 نیست**؛ تا آن زمان default مانع شکست درج می‌شود، ولی هر ماه بدون پارتیشن ریسک این وضعیت را دارد.

## 5. رویدادهای سیم‌کشی‌شده
- `rbac.role.grant|revoke` (success/denied/error)، `rbac.role_change.request|approve` (success/denied/error؛ denied پس از rollback ثبت می‌شود)، grant پیش‌فرض `client` هنگام ورود (error اگر نقش seed نشده باشد).
- امنیتی: `privilege_change` (info/warning/critical)، `otp_failed`، `otp_locked`، `rate_limited`، `refresh_reuse_detected` (critical). هر خطای واقعی دقیقاً یک رویداد؛ no-op idempotent رویداد نمی‌سازد.
- `actor_roles` = نقش‌های فعال لحظهٔ رویداد؛ IP/UA/request_id از context (UA بدون کاراکتر کنترلی، ≤255).
- لاگ ساخت‌یافتهٔ قبلی حفظ شد. معماری: پورت `apps.common.contracts.audit` (rbac/identity هرگز `apps.audit` را import نمی‌کنند؛ ۳ قرارداد import-linter جدید، جمعاً ۱۱).

## 6. مجوز
`audit.security_event.resolve` در کاتالوگ RBAC تعریف شد و **به هیچ نقشی داده نشده** (P-24 فقط `rbac.role.*` را به `super_admin` می‌دهد). تا تصمیم مالک (پرسش باز برای M2.8) هیچ‌کس نمی‌تواند رویداد امنیتی را resolve کند؛ بررسی در لایهٔ service است.

## 7. تست‌ها
503 تست محلی (پس از R1..R3) (PostgreSQL 16.15/Redis 7) PASS: واحد redaction/context؛ یکپارچگی: درج و اعتبارسنجی، رد UPDATE/DELETE، مرز ماه UTC، partition گمشده/ایجاد دیرهنگام/همزمانی، resolution و مجوز، blocklist، سیم‌کشی RBAC/Identity در success/denied/error، عدم نشت OTP/توکن/تلفن، rollback، شکست sink (strict لغو می‌کند، denied پنهان نمی‌شود). ruff/format/mypy/import-linter (11)/`makemigrations --check`/OpenAPI سبز؛ migration از صفر + rollback + اعمال مجدد OK.
بازبینی مالک روی `beb8c28` (کامنت PR #11) یافتهٔ **M2.5-R1** را ثبت کرد: sanitizer قبلی denylist/heuristic بود و مثلاً `{"note": "person@example.com"}` را می‌پذیرفت. اصلاح: allowlist واقعی کلید+نوع/قالب، رد کامل متن آزاد، سازگارسازی call-siteها (`why` در approve به enum ثابت)، و تست‌های منفی برای email، نام فارسی/لاتین، نشانی و داده کوتاه در کلیدهای ظاهراً بی‌خطر (`reason`, `why`, `role`, `note`…). تعداد تست محلی پس از اصلاح 487 است (تست‌های denylist قدیمی حذف/بازنویسی شد).
بازبینی مستقل (عامل جداگانه، بدون زمینهٔ نوشتن) یافته‌هایی داشت که اصلاح شد: سرکوب denied با `role_code` خصمانه، intهای بزرگ، ارقام فارسی/قالب‌دار، race ایجاد پارتیشن (با تست همزمانی)، NUL در UA، لاگ‌جعلی.

## 8. CI

**اعتبارسنجی پس از ادغام:** `main`، commit `2762c21ca305fba032604e40861f0a5190cb2410` — push Run `49515260728`، هر ۵ job (`test`, `docker`, `lint`, `security`, `compose-smoke`) موفق.
**وضعیت فعلی (آخرین HEAD کد):** `4a412f5` — push `49450185226` / pull_request `49450191974`، هر دو ۵/۵؛ 503 تست محلی. HEAD مستندات پیشین `ee0150a` — push `49450461896` / pull_request `49450467121`، هر دو ۵/۵؛ HEAD مستندات `59b4dc3` — push `49450959703` / pull_request `49450966280`، هر دو ۵/۵ (ثبت‌شده در کامنت PR). هر کامیت مستنداتی بعدی CI خودش را دارد که در کامنت PR ثبت می‌شود (این فایل نمی‌تواند شناسهٔ CI کامیت خودش را شامل شود) و اعتبارسنجی مجدد کد نیست.

**تاریخچه (برای ردیابی؛ وضعیت فعلی نیستند):**
| HEAD | نوع | push / pull_request | توضیح |
|---|---|---|---|
| `52b18b4` | کد | `49442390133` / `49442398352` | قبل از R1 |
| `beb8c28` | مستندات | `49442611923` / `49442618557` | قبل از R1 |
| `f3a3402` | کد | `49443644421` / `49443651507` | پس از R1 (allowlist)؛ 487 تست |
| `4a412f5` | کد | `49450185226` / `49450191974` | پس از R2/R3؛ 503 تست |

بازبینی‌های مالک: **R1** (sanitizer denylist ⇒ allowlist واقعی)، **R2** (GUC `audit.partition_move` قابل‌دور‌زدن ⇒ حذف کامل استثنا و انتقال ردیف؛ fail-closed)، **R3** (مقدار آزاد در `role` ⇒ فقط کاتالوگ نقش‌ها/`invalid`)، و ناسازگاری مستنداتی ردیف جدول تهدید (اصلاح شد). تست‌های PostgreSQL واقعی R2: `set_config` با on/true در scope session/local، سپس DELETE از default/parent و UPDATE رد می‌شود و ردیف باقی می‌ماند.

## 9. هشدارها و محدودیت‌ها
- نقش DB برنامه در dev ابرکاربر است؛ REVOKE موثر نیست و trigger/TRUNCATE برای ابرکاربر قابل‌دور زدن است. در production باید نقش برنامهٔ غیرمالک بدون DELETE/TRUNCATE ساخته شود (تصمیم استقرار؛ ثبت نشده).
- IP ثبت‌شده `REMOTE_ADDR` است؛ پشت reverse proxy آدرس proxy می‌شود. کنترل trusted-proxy تصمیم/دستور جدا می‌خواهد (پیشنهاد به DECISIONS §2).
- رویدادهای `error` در `approve_privileged_change` برای فراخوانندهٔ احرازشده نرخ‌محدود نیستند.
- ستون‌های `ip` و `user_agent` طبق DATABASE §22 دادهٔ آزاد مشتق از درخواست‌اند (UA بدون کاراکتر کنترلی و ≤255)؛ قابل‌ثبت‌بودن آن‌ها تصمیم طراحی است. افزودن کلید جدید به `FIELDS` تغییر کد و بازبینی می‌خواهد.
- بدون پاک‌سازی/نگهداشت (retention) پارتیشن‌های قدیمی (تصمیم آینده).
