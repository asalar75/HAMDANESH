# گزارش Phase 02 — گام اول: M2.1 و M2.2 (در جریان؛ COMPLETE اعلام نشده)

شاخه: `hamdanesh-phase-02` (از `main` در `4425a4b`) · مجوز: دستور صریح مالک (`docs/prompts/PHASE-02-EXECUTION-M2.1-M2.2.md`). این PR فقط M2.1 و M2.2 را می‌پوشاند؛ Phase 02 به‌عنوان کل **COMPLETE نیست** و ادغام فقط با مالک است.

## 1. محدودهٔ واقعی
**انجام‌شده**
- **M2.1 (بخش مستقل از P-06):** ماژول `apps/identity` با جدول‌های `identity_users` و `identity_otp_challenges` دقیقاً طبق `docs/DATABASE.md` §2 (UUIDv4، UTC، CHECKهای status/purpose، ایندکس‌های مستند، `avatar_file_id` بدون FK چون `documents_files` در Phase 03 است). افزون بر مستند: CHECK `attempts <= max_attempts` (سقف تلاش در سطح DB).
- **M2.2:** سرویس OTP (صدور/تحویل/تأیید)، rate limit روی Redis، Adapter تحویل (Fake برای dev/test؛ `disabled` برای production)، و `POST /api/v1/auth/otp/request` (202، قالب پاسخ طبق `docs/API.md` §9.1).

**عمداً موکول‌شده (با دلیل)**
| مورد | دلیل |
|---|---|
| `identity_sessions` و `POST /auth/otp/verify` و refresh/rotation/reuse detection | وابسته به gate **P-06** (تثبیت JWT+refresh یا نشست opaque)؛ verify توکن برمی‌گرداند. منطق «تأیید کد» به‌صورت سرویس `verify_otp` پیاده و تست شده ولی endpoint عمومی ندارد. |
| `identity_devices` | در مستند فقط با sessions/push معنا دارد (`device_id` در sessions؛ `push_token` پس از MVP — D-21)؛ بدون sessions بی‌مصرف. |
| `identity_consents` | قرارداد جدول روشن است ولی نقطهٔ ثبت رضایت (در کدام flow) در اسناد مشخص نیست؛ حدس زده نشد. |
| FK `common_idempotency_keys.user_id → identity_users` | یادداشت Phase 01 آن را برای Phase 02 گذاشته؛ اما وابستگی migration از `common` به `identity` یک تصمیم معماری مرزی است (قرارداد import-linter اکنون `common` را مستقل از `identity` نگه می‌دارد). نیازمند تصمیم/دستور بعدی. |
| لایهٔ «دستگاه» در rate limit (شماره/IP/دستگاه) | مفهوم دستگاه ثبت‌شده وجود ندارد؛ فقط شماره و IP پیاده شد. `device_fingerprint_hash` اگر هدر `X-Device-Fingerprint` بیاید فقط به‌صورت هش ذخیره می‌شود. |
| purposeهای `change_phone` / `sensitive_action` | نیازمند کاربر احراز‌شده (M2.3+)؛ ستون/CHECK موجود است ولی سرویس/endpoint فقط `login` را می‌پذیرد. |
| M2.3–M2.8 | خارج از محدودهٔ این گام. |

## 2. رفتار و امنیت (آنچه پیاده شده)
- کد ۶ رقمی با `secrets` (CSPRNG)؛ در DB فقط `HMAC-SHA256(OTP_HMAC_KEY, challenge_id:phone:code)`؛ مقایسه با `hmac.compare_digest`؛ مصرف یک‌بار؛ TTL ۱۲۰ ثانیه؛ ۵ تلاش (SECURITY §2، DATABASE).
- شمارش تلاش و مصرف زیر `SELECT … FOR UPDATE` در یک تراکنش؛ ۲۰ تلاش موازی غلط هرگز بیش از ۵ نمی‌شود؛ ۱۲ تأیید موازی درست دقیقاً یک موفقیت دارد. درخواست جدید چالش‌های زندهٔ قبلی را باطل می‌کند.
- پاسخ‌ها: شمارهٔ موجود/ناموجود یکسان؛ کد/شماره هرگز در پاسخ، log یا کلید Redis (فقط هش) نمی‌آید.
- Rate limit در Redis با Lua اتمیک (INCR+EXPIRE): cooldown 60 ثانیه (مستند)، سقف روزانهٔ شماره، سقف ساعتی IP، قفل تصاعدی شماره پس از اتمام تلاش‌ها (پایه ۳۰۰ ثانیه × 2^(n−1)، سقف ۲۴ ساعت). **اعداد سقف روزانه/ساعتی/قفل مصوبهٔ مالک یا مستند نیستند**؛ پیش‌فرض‌های پیاده‌سازی با env قابل تنظیم‌اند و باید مالک تأیید کند (`OTP_RATE_PHONE_PER_DAY=10`، `OTP_RATE_IP_PER_HOUR=30`، `OTP_LOCK_BASE_SECONDS=300`).
- Fail-closed: Redis در دسترس نباشد ⇒ 503 و هیچ چالشی ساخته نمی‌شود؛ تحویل `disabled` ⇒ 503 `otp_delivery_unavailable` **پیش از** ساخت ردیف/مصرف سهمیه.
- **OQ-SMS:** فقط Fake. در production `OTP_DELIVERY_BACKEND` فقط `disabled` پذیرفته می‌شود (`fake`/هر مقدار دیگر ⇒ ImproperlyConfigured)، Fake علاوه بر آن بدون `OTP_FAKE_DELIVERY_ALLOWED` (فقط dev/test) ساخته نمی‌شود. هیچ SMS واقعی/provider/credential/هزینه/اتصال بیرونی اضافه نشد.
- `OTP_HMAC_KEY` در production اجباری و حداقل ۳۲ نویسه است (کلید جدید محیطی؛ بدون مقدار واقعی در مخزن). این به‌روزرسانی تست‌های settings را لازم کرد (env تست‌ها افزوده شد؛ هیچ تستی ضعیف نشد).

## 3. تناقض ثبت‌شده
AC-01 در `docs/SRS.md` «بعد از N تلاش» می‌گوید ولی `docs/SECURITY.md` و `docs/DATABASE.md` عدد **5** را دارند؛ طبق دستور، همان 5 اجرا شد و SRS اصلاح نشد.

## 4. مدل/API/migration
- Migration: `identity.0001_identity_users_otp` (reversible؛ apply → rollback → apply از صفر روی PostgreSQL موفق؛ `makemigrations --check` بدون تغییر).
- API: `POST /api/v1/auth/otp/request` → 202 `{data:{challenge_id, expires_in, resend_after}}`؛ خطاها: 400 `validation_error`، 429 `rate_limited` (+`Retry-After`)، 503 `service_unavailable` / `otp_delivery_unavailable`. OpenAPI: `spectacular --fail-on-warn` rc=0؛ مسیر verify در schema نیست.
- تغییرات پیکربندی: `import-linter` دو قرارداد افزوده شد (لایه‌های identity؛ `common` وابسته به `identity` نباشد). وابستگی/lockfile/Docker/CI/Compose **تغییر نکرد**.

## 5. تست‌ها و شواهد
- تست‌های جدید: 54 (کل 120 ← 174): unit (نرمال‌سازی شماره)، integration (سرویس OTP روی PostgreSQL/Redis واقعی: هش، انقضا، مصرف یک‌بار، سقف تلاش، همزمانی، rate limit، قفل تصاعدی، Redis قطع، disabled/Fake)، API (قرارداد، یکسانی پاسخ، 429/503، OpenAPI)، settings production (کلید اجباری، `fake` رد می‌شود).
- **محلی** (PostgreSQL 16.15، Redis 7.0.15 — نه نسخه‌های CI): 174 passed؛ ruff check/format، mypy (77 فایل)، import-linter (5 kept / 0 broken)، `makemigrations --check`، `spectacular --fail-on-warn` موفق.
- Mutation محلی (تست‌ها باید fail کنند): حذف قفل ردیف ⇒ 2 fail؛ عدم شمارش تلاش ⇒ 4 fail؛ عدم باطل‌سازی چالش قبلی ⇒ 1 fail؛ لو رفتن کد در log ⇒ 1 fail؛ جابه‌جایی بررسی delivery ⇒ 2 fail. **ثابت‌بودن زمان مقایسه (constant-time) با تست رفتاری قابل اثبات نیست؛ فقط با بازبینی کد (`hmac.compare_digest`).**
- **CI روی commit کد `dac391c`:** Run 49093736638 (`push`) — هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`؛ test: PostgreSQL 17.12، **174 passed**؛ import-linter 5 kept / 0 broken؛ `makemigrations --check` «No changes detected»؛ compose-smoke (Compose با ایمیج ساخته‌شده از lock) موفق. جزئیات ریز compose-smoke (outage/healthcheck) برای این Run در این گزارش جداگانه بازبینی نشد؛ فقط نتیجهٔ job ثبت می‌شود.

## 6. گاتهای باز و ریسک‌ها
- **P-06** پیش از M2.3 (و هرگونه session/refresh)؛ **P-01 / P-16** پیش از M2.7؛ **P-15** پیش از M2.8؛ **OQ-SMS** پیش از OTP واقعی. P-17 و همهٔ OQها باز؛ `docs/DECISIONS.md` تغییر نکرد.
- ریسک: IP کلاینت از `REMOTE_ADDR` گرفته می‌شود؛ پشت reverse proxy باید پیش از انتشار تصمیم دربارهٔ اعتماد به `X-Forwarded-For` گرفته شود (در غیر این صورت سقف IP روی IP پراکسی اعمال می‌شود).
- ریسک: در dev، Fake کد را فقط در حافظهٔ فرایند نگه می‌دارد؛ برای آزمون دستی راه نمایش کد وجود ندارد (عمداً، تا کد در log نیاید).
- ریسک: کاربر `deactivated` هنگام ورود مسدود نمی‌شود (API.md فقط `suspended/banned` را `account_restricted` می‌داند)؛ در صورت نیاز مالک روشن کند.
- ریسک: `OTP_RATE_*` تأییدنشده (بالا).

## 7. CI
- مبنای اعتبارسنجی کد این گام: Run 49093736638 روی `dac391c` (بالا). کامیت‌های مستنداتی بعدی روی همین شاخه فقط‌مستندات‌اند و CI آن‌ها بازاعتبارسنجی کد نیست؛ نتیجهٔ آن‌ها در توضیحات PR ثبت می‌شود.
