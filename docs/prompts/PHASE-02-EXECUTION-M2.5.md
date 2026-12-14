# دستور اجرای Phase 02 — M2.5: Audit پایه

## وضعیت و اختیار
- مخزن: `asalar75/HAMDANESH`
- مبنای اجرا: `main` پس از ادغام M2.4 (PR #8، commit `3c01047b89c32a40c5e2d86fba1bd6c41dcc4062`).
- فقط milestone **M2.5 / audit پایه**؛ اجرای آن فقط پس از سبز شدن CI پس از ادغام M2.4.
- اختیار مالک: پیشبرد مراحل عادی تا پایان پروژه با تصمیم فنی ناظر مجاز است؛ همهٔ تصمیم‌ها و شواهد را در GitHub ثبت کنید.
- PR #4 باید کاملاً دست‌نخورده بماند: نه edit، نه rebase، نه merge، نه close.
- فقط Backend. هیچ Flutter، Admin UI، API عمومی audit viewer، یا milestoneهای M2.6–M2.8 و Phase03 به بعد اجرا نشود.
- هیچ سرویس خارجی/پولی، provider، credential یا دادهٔ واقعی ایجاد نشود.

## هدف
ساخت ماژول `apps.audit` و لایهٔ service برای ثبت رویدادهای حسابرسی و امنیتی مطابق:
- `docs/DATABASE.md` §22 (audit_events، audit_security_events، audit_blocklist)
- `docs/SECURITY.md` §9 و §4
- `docs/ARCHITECTURE.md` و قراردادهای موجود در `docs/API.md`
بدون تغییر معنای تصمیم‌های مصوب و بدون بستن OQهای باز.

## محدودهٔ پیاده‌سازی
1. ایجاد ماژول `backend/apps/audit` با مدل‌ها، migrationها، serviceها و تست‌های مستقل.
2. پیاده‌سازی schema مستندشده:
   - `audit_events`: UUIDv4، occurred_at، actor_user_id، snapshot نقش‌ها در لحظه، action، target، IP، user_agent، request_id، outcome و metadata.
   - `audit_security_events`: نوع/severity، user اختیاری، زمان، IP/device و details؛ resolved_at/resolved_by فقط مطابق schema.
   - `audit_blocklist`: kind، value_hash، reason، created_by، created_at و expires_at؛ مقدار خام شماره/شناسهٔ دستگاه ذخیره نشود.
3. رعایت قرارداد پارتیشن ماهانهٔ `audit_events` و کلید مرکب `(id, occurred_at)`؛ partition strategy باید برای تاریخ‌های آینده و داده‌های خارج از بازه fail-safe باشد. از راهکار سادهٔ غیرپارتیشن‌بندی‌شده بدون ثبت دلیل و اصلاح قرارداد استفاده نکنید.
4. رویدادهای `audit_events` فقط-افزودنی باشند: trigger دیتابیس برای رد UPDATE/DELETE؛ privilege/REVOKE فقط با نقش DB موجود و مستندشده، بدون شکستن مهاجرت/Compose فعلی. هیچ مسیر عمومی برای ویرایش یا حذف رویداد نسازید.
5. ساخت API داخلی service با ورودی typed/validated و نام‌گذاری action/kind پایدار؛ ثبت actor_roles از نقش‌های فعال در لحظه و گرفتن request_id/IP/user-agent از context موجود، بدون وابستگی حلقوی بین ماژول‌ها.
6. اتصال رویدادهای حساس موجود به audit service، حداقل:
   - RBAC: grant/revoke، privileged change requested/approved/denied و default client grant.
   - Identity: refresh token reuse، OTP failure/lock/rate-limit و رخدادهای امنیتی مرتبطی که در کد فعلی وجود دارند.
   - رویدادهای مجاز/ردشده باید outcome درست داشته باشند؛ در رخدادهای denied نیز actor/target تا حد دادهٔ موجود ثبت شود.
7. حذف نشدن logging ساخت‌یافتهٔ فعلی تا زمانی که ثبت audit قابل‌اتکا و تست‌شده باشد؛ از ثبت دوگانهٔ ناخواسته یا درج تکراری در retry جلوگیری کنید.
8. metadata/details فقط دادهٔ حداقلی و allowlist‌شده: **هرگز** OTP، access/refresh token، hash توکن، secret، شمارهٔ کامل تلفن، PAN، متن مدارک، رمز عبور یا payload حساس خام ثبت نشود. محدودیت طول/حجم و نوع داده اعمال شود.
9. خطای audit نباید اطلاعات حساس را افشا کند یا خطای اصلی authorization را بپوشاند. رفتار transaction برای رویدادهای موفق باید مستند و تست شود؛ رویداد موفقِ عملیات حساس تا حد امکان با همان transaction اتمیک باشد. خطای ثبت رویداد امنیتی باید به‌صورت امن و آشکار log شود، نه اینکه بی‌صدا نادیده گرفته شود.
10. هیچ endpoint، پنل، export، search عمومی، audit viewer یا تغییر نقش DB خارج از نیاز migration اضافه نشود.

## امنیت و قیود
- Least privilege و fail-closed حفظ شود؛ audit هیچ‌گاه مجوز دسترسی اعطا نمی‌کند.
- actor/target از ورودی احراز‌شده/دادهٔ معتبر سرور گرفته شوند؛ به actor یا role اعلام‌شده از client اعتماد نشود.
- برای `audit_blocklist` فقط hash یا IP نرمال‌شده ذخیره شود؛ از ذخیرهٔ مقدار خام حساس اجتناب کنید.
- UUIDv4، زمان UTC، و قراردادهای موجود حفظ شوند.
- ماژول audit نباید import خلاف جهت یا وابستگی حلقوی ایجاد کند؛ import-linter باید سبز بماند.
- هیچ تصمیم باز (از جمله OQها و P-17) را Approved نکنید؛ تغییر schema خارج از مستندات را ابتدا در گزارش به‌عنوان پیشنهاد بیاورید، نه تصمیم مصوب.

## تست‌های الزامی
- ساخت و اعتبارسنجی هر نوع رویداد؛ actor اختیاری/target اختیاری و outcomeهای مجاز.
- عدم ثبت فیلدهای ممنوع و محدودیت metadata/details (از جمله رشته‌های طولانی/ساختارهای نامعتبر).
- trigger دیتابیس: UPDATE و DELETE روی audit_events رد شوند.
- مرز پارتیشن ماهانه، ایجاد/وجود partition برای ماه جاری/آینده و رفتار تاریخ بدون partition.
- security event resolution مطابق قرارداد و کنترل مجوز service-level.
- ثبت رخدادهای RBAC/Identity در success/denied/error بدون افشای OTP/token/PII خام.
- تست transaction/rollback برای رویدادهای مرتبط با عملیات حساس.
- تست‌های integration روی PostgreSQL واقعی؛ SQLite جایگزین نشود.
- تست import-linter و OpenAPI/schema checks موجود.
- اجرای `makemigrations --check --dry-run`، migration از صفر، rollback و apply مجدد.
- کل suite و هر دو CI event روی HEAD نهایی؛ هر دو باید ۵/۵ job سبز باشند.

## فایل‌ها و مستندات
- فقط فایل‌های لازم در `backend/apps/audit/**` و تست‌های مرتبط.
- به‌روزرسانی `docs/DATABASE.md`، `docs/SECURITY.md`، `docs/API.md` فقط در صورت تغییر واقعی قرارداد، `CHANGELOG.md`، گزارش `docs/reports/PHASE-02-M2.5-REPORT.md` و `NEXT.md`.
- گزارش شامل scope، مدل تهدید، schema، migration، روش پارتیشن‌بندی، رویدادهای متصل‌شده، redaction، تست‌ها، CI run IDs، warnings و هر محدودیت باقی‌مانده باشد.
- در پایان، وضعیت M2.5 را فقط پس از تکمیل تمام معیارها اعلام کنید؛ M2.6–M2.8 شروع‌نشده باقی بمانند.

## روند GitHub
1. شاخهٔ مستقل از آخرین `main` بسازید؛ پیش از شروع، SHA مبنا را ثبت کنید.
2. پیاده‌سازی را در commitهای کوچک و قابل‌بازبینی انجام دهید.
3. PR را Draft باز کنید؛ محدوده و معیارهای پذیرش را در body بنویسید.
4. قبل از Ready، audit مستقل diff، migration، permissions، data handling و tests انجام دهید.
5. هر یافته را رفع و روی HEAD نهایی CI push و pull_request را ۵/۵ سبز کنید.
6. پس از گزارش بازبینی نهایی، PR را Ready و با squash ادغام کنید؛ سپس CI پس از ادغام را بررسی کنید.
7. M2.6 را تا تکمیل M2.5 آغاز نکنید.
