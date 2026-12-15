# دستور اجرای Phase 02 — M2.6: پروفایل کاربر و `/api/v1/me` (Backend)

> منشأ: Issue #13 و دستور لازم‌الاجرای مالک در همان Issue. این فایل **فقط دستور** است؛ پیاده‌سازی کد پس از ادغام PR مستندات همین فایل و با دستور صریح شروع می‌شود.

## وضعیت و اختیار
- مخزن: `asalar75/HAMDANESH`. مبنای اجرا: `main` پس از ادغام PR مستندات این فایل (در لحظهٔ نگارش: `ec651b672c5740497199e72500175ae550e1b1d2`، CI پس از ادغام Run `49520914599` ۵/۵).
- شاخهٔ اجرا: **`hamdanesh-phase-02-m2.6`** (نام باید با `hamdanesh-phase-*` شروع شود؛ `ci.yml` فقط برای `main` و `hamdanesh-phase-*` رویداد `push` اجرا می‌کند؛ شاخهٔ `docs/*` هرگز push run نمی‌گیرد).
- فقط M2.6. هیچ‌چیز از M2.7 (Flutter)، M2.8 (Admin) و Phase 03 اجرا نشود. فقط Backend.
- PR #4 کاملاً دست‌نخورده (read-only).
- هیچ سرویس خارجی/پولی/راز؛ هیچ دادهٔ واقعی کاربر در تست/مستند/لاگ.
- هیچ OQ یا P تأییدنشده با استنباط بسته/تأیید نشود؛ هر ابهام = ثبت در `docs/DECISIONS.md` §2 (پیشنهادی)، نه تصمیم.

## گام صفر (پیش از هر تغییر)
بررسی واقعی `main`: `apps/identity` (مدل `User` با فیلدهای پروفایل از قبل موجود است: `display_name`, `first_name`, `last_name`, `avatar_file_id`, `bio`, `locale`, `timezone`, `country_code`)، `apps/rbac` (`active_role_codes`)، `apps/audit` (فقط از طریق پورت `apps.common.contracts.audit`)، `apps/common` (قالب پاسخ/خطا، `BearerJWTAuthentication`). مدل/فیلد/endpoint تکراری نساز. **انتظار می‌رود migration لازم نباشد**؛ اگر لازم شد، توقف و گزارش دلیل قبل از ادامه.

## دامنهٔ پیاده‌سازی
1. `GET /api/v1/me` و `PATCH /api/v1/me`، احراز هویت اجباری با همان `BearerJWTAuthentication`/`IsAuthenticated`؛ فقط رکورد کاربر احراز‌شده (شناسه هرگز از URL/body نمی‌آید ⇒ IDOR ساختاراً ناممکن). حساب `suspended/banned/deactivated` ⇒ `403 account_restricted` (رفتار موجود auth؛ بازتعریف نشود).
2. قالب پاسخ `{"data": {...}}` و خطاها طبق `docs/API.md` §4/§6.
3. **فیلدهای قابل‌خواندن (فهرست بسته، serializer صریح):** `id`, `display_name`, `first_name`, `last_name`, `bio`, `locale`, `timezone`, `country_code`, `phone_verified` (bool)، `roles` (فقط از `rbac.services.access.active_role_codes`)، `created_at`. شمارهٔ تلفن خام، `status`، `is_staff`، `last_login_at`، `deleted_at`، `avatar_file_id` در پاسخ نیست (آواتار وابسته به `documents_files` Phase 03 است). *انتخاب «بدون شمارهٔ خام» محافظه‌کارانه است و باید به‌عنوان پیشنهاد در DECISIONS §2 ثبت شود (مثلاً M2.6-Q1)، نه تصمیم مصوب.*
4. **فیلدهای قابل‌ویرایش در `PATCH`:** فقط `display_name`, `first_name`, `last_name`, `bio`, `locale`, `timezone`. `country_code` و هر چیز دیگر فقط‌خواندنی (تغییر کشور نیازمند تصمیم مالک ⇒ پیشنهاد/OQ).
   - فیلد ناشناخته یا فقط‌خواندنی (از جمله `status`, `roles`, `phone`, `is_staff`, `id`, `avatar_file_id`) ⇒ `400 validation_error` با `details[].field`؛ هیچ mass assignment (`ModelSerializer` با `fields="__all__"` ممنوع).
   - اعتبارسنجی سخت‌گیرانه: trim؛ طول مطابق DB (`display_name` ≤120، `first_name/last_name` ≤80، `bio` ≤ سقف صریح و مستند در کد/گزارش، مثلاً 1000، چون DB محدودیت ندارد ⇒ ثبت به‌عنوان پیشنهاد)؛ رد کاراکترهای کنترلی/NUL؛ `timezone` باید IANA معتبر (`zoneinfo`)؛ `locale` فقط الگوی `^[a-z]{2}(-[A-Z]{2})?$` (فهرست زبان‌های مجاز تصمیم مالک است ⇒ OQ/پیشنهاد)؛ `null` برای پاک‌کردن فیلدهای اختیاری مجاز؛ بدنهٔ خالی `{}` ⇒ `400`.
   - به‌روزرسانی اتمیک؛ `updated_at` به‌روز؛ بازگرداندن پروفایل به‌روز.
5. **`DELETE /api/v1/me` پیاده‌سازی نمی‌شود.** مستندات فقط «درخواست غیرفعال‌سازی» می‌گویند؛ قرارداد دقیق (وضعیت‌ها، ابطال نشست‌ها، ناشناس‌سازی طبق DATABASE «حساب غیرفعال»، حفظ ارجاع مالی/audit، OQ-LEGAL-PRIVACY) استنباط‌پذیر نیست. شکاف را در گزارش و DECISIONS §2 ثبت کن؛ مسیر را route نکن.
6. **Audit (فقط از طریق پورت `apps.common.contracts.audit`؛ بدون import از `apps.audit`):** هر `PATCH` که واقعاً چیزی را تغییر داده رویداد موفق `identity.profile.update` (`target_type=user`, actor=target=کاربر جاری) را **strict و در همان تراکنش** ثبت کند؛ no-op (بدون تغییر مقدار) رویداد نسازد. ثبت رد/خطای اعتبارسنجی لازم نیست مگر قرارداد موجود بخواهد. metadata فقط نام فیلدهای تغییرکرده: کلید جدید `changed_fields` در allowlist `apps/audit/services/redaction.py` با اعتبارسنج «زیرمجموعهٔ بستهٔ فیلدهای قابل‌ویرایش» (مقدار آزاد پذیرفته نشود)؛ **هرگز مقدار قدیم/جدید، نام، bio یا هر PII ثبت نشود**؛ تست منفی لازم است. اگر نیاز به رویداد امنیتی نبود، رویداد امنیتی نساز.
7. OpenAPI (drf-spectacular) برای هر دو متد با schema صریح (request/response/errors)؛ `spectacular --fail-on-warn` سبز.
8. مستندات: `docs/API.md` §9.2 فقط برای ثبت قرارداد واقعی (فیلدها/خطاها)؛ `docs/SECURITY.md` §9 برای کلید جدید allowlist؛ `docs/DECISIONS.md` §2 (پیشنهادها/OQها)؛ `CHANGELOG.md`؛ `docs/reports/PHASE-02-M2.6-REPORT.md`؛ `NEXT.md`.

## خارج از دامنه
پروفایل متخصص/مدارک/تأیید (Phase 03)؛ تغییر نقش/مجوز و هر مدیریت RBAC؛ تغییر شمارهٔ تلفن؛ OTP/SMS واقعی؛ نشست/توکن؛ تنظیمات اعلان/push token؛ آپلود/آواتار؛ شبکهٔ اجتماعی، جستجو، رزرو، مالی؛ هر تغییر در RBAC/audit به‌جز کلید allowlist بالا؛ rate-limit جدید (جدول §8 API «پیشنهادی» است؛ زیرساخت جدید نساز مگر موجود باشد و فقط گزارش کن).

## قیود ثابت
Modular Monolith و import-linter (نه import معکوس از `apps.audit`؛ `identity` به rbac فقط از طریق services)؛ کنترل دسترسی در لایهٔ service و view؛ UUIDv4؛ UTC؛ بدون ستون `currency`؛ هیچ تصمیم مصوب تغییر نکند؛ شاخهٔ مستقل؛ بدون commit روی `main`؛ بدون force-push/rewrite/حذف شاخه؛ پیام کامیت و بدنهٔ PR با خطوط attribution مقرر.

## تست‌های الزامی (PostgreSQL/Redis واقعی؛ SQLite ممنوع)
- بدون توکن/توکن نامعتبر/منقضی ⇒ `401`؛ حساب محدود ⇒ `403 account_restricted`.
- `GET` پروفایل خود؛ ساختار دقیق پاسخ و **نبود** فیلدهای ممنوع (شمارهٔ خام، status، is_staff…).
- `PATCH` موفق (تک‌فیلد/چندفیلد/پاک‌کردن با `null`)، trim، حدود طول، timezone/locale نامعتبر، کاراکتر کنترلی، بدنهٔ خالی، نوع داده نادرست.
- فیلد ممنوع/ناشناخته ⇒ `400` و **هیچ تغییری در DB**؛ mass-assignment (`status`, `roles`, `is_staff`, `id`, `phone`, `avatar_file_id`, `country_code`) تلاش‌شده ⇒ رد.
- IDOR: کاربر A با هیچ ترفندی (شناسهٔ B در body/query/header) رکورد B را نمی‌خواند/تغییر نمی‌دهد.
- Audit: رویداد `identity.profile.update` فقط با تغییر واقعی، در همان تراکنش (rollback ⇒ بدون رویداد؛ شکست ثبت strict ⇒ لغو تغییر)، `changed_fields` فقط نام فیلد، **بدون** مقدار/PII؛ no-op رویداد ندارد؛ تست منفی allowlist (`changed_fields` با مقدار آزاد/ناشناخته رد شود).
- `DELETE /api/v1/me` ⇒ `405`/`404` (route نشده) و تست آن.
- OpenAPI، import-linter (قراردادهای موجود سبز)، ruff/format/mypy، `makemigrations --check --dry-run`، کل suite محلی.
- **CI روی HEAD نهایی برای هر دو event (`push` و `pull_request`) ۵/۵ سبز** (شاخه `hamdanesh-phase-02-m2.6` ⇒ push run تضمین است).

## روند GitHub
1. شاخهٔ `hamdanesh-phase-02-m2.6` از `main` جاری؛ Draft PR با دامنه و معیار پذیرش در بدنه و SHA مبنا.
2. اجرا، تست، گزارش `PHASE-02-M2.6-REPORT.md` (دامنه، فیلدها، تهدید، تصمیم‌های پیشنهادی، تست‌ها، شناسهٔ Runها، محدودیت‌ها، شکاف DELETE).
3. بازبینی مستقل diff پیش از Ready؛ رفع یافته‌ها (هر یافته با تست)؛ اصلاح هر مورد با کامیت جدید و CI مجدد هر دو event.
4. ادغام فقط با دستور/تأیید صریح مالک پس از بازبینی مستقل و CI سبز هر دو event؛ سپس بررسی `main` و CI پس از ادغام؛ سپس **توقف**. M2.7 شروع نمی‌شود.
5. پس از هر نوبت بررسی، نتیجهٔ واقعی، مانع، شرط عبور و گام بعدی را در Issue/PR مرتبط ثبت کن (دستور دائمی مالک).

## شرایط پایان M2.6
دو endpoint کار و تست‌شده؛ `DELETE` به‌صراحت مستند‌شده به‌عنوان شکاف؛ audit بدون PII؛ OpenAPI/مستندات/گزارش/NEXT/CHANGELOG هم‌خوان؛ CI هر دو event ۵/۵؛ ادغام با تأیید مالک؛ `main` و CI پس از ادغام سبز.
