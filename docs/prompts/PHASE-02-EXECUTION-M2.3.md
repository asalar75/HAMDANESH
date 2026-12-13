# اجرای Phase 02 — گام دوم (فقط M2.3: نشست و چرخش توکن)

## مجوز و مبنا
مالک در 2026-12-13 دستور ادامه داده و اختیار تصمیم P-06 را به ناظر واگذار کرده است. P-06 در `docs/DECISIONS.md` با commit `bc5f73fbe07d15f55b32c1d0dec1e54ffbd5b947` Approved شده است.
مخزن: `asalar75/HAMDANESH`
شاخهٔ اجرا: `hamdanesh-phase-02-m2.3` که از main پس از ثبت P-06 ساخته شده است.
PR #5 (M2.1/M2.2) ادغام شده است؛ مبنای کد، main فعلی است. پیش از هر تغییر، HEAD شاخه و main را بررسی کن؛ اگر main جلو رفته، تغییرات را بررسی و شاخه را با main به‌روز کن، بدون force-push و بدون حذف تغییرات.

## محدودهٔ مجاز — فقط M2.3
پیاده‌سازی نشست و مدیریت توکن برای Backend:
1. مدل و migration نشست‌های `identity_sessions` مطابق `docs/DATABASE.md` و تصمیم P-06.
2. Access JWT کوتاه‌عمر و Refresh Token چرخشی و opaque؛ فقط hash امن Refresh Token در DB ذخیره شود.
3. اتصال صدور نشست به OTP verify موجود در M2.2؛ پاسخ API توکن‌ها مطابق `docs/API.md`.
4. endpoint چرخش `POST /api/v1/auth/token/refresh`.
5. خروج از نشست جاری و مدیریت نشست‌ها مطابق قرارداد مستندشده: `POST /api/v1/auth/logout`، `GET /api/v1/auth/sessions` و `DELETE /api/v1/auth/sessions/{id}`.
6. احراز JWT و کنترل وضعیت نشست، با حفظ سازگاری با الگوی فعلی DRF و آماده‌سازی محدود برای استفادهٔ بعدی WebSocket؛ WebSocket ticket در این milestone ساخته نشود.
7. OpenAPI، تست‌ها و مستندات مرتبط.

## تصمیم P-06 — قطعی و لازم‌الاجرا
- Access token: JWT کوتاه‌عمر؛ مقدار هدف ۱۵ دقیقه طبق API/SECURITY، مگر اینکه کد/سند موجود دلیل مشخصی برای تغییر داشته باشد. مقدار در تنظیمات قابل‌پیکربندی و در تست‌ها قابل کنترل باشد.
- Refresh token: رشتهٔ opaque با entropy کافی و تولید CSPRNG؛ در DB فقط hash رمزنگارانهٔ مناسب (ترجیحاً SHA-256 روی توکن تصادفی با entropy بالا) ذخیره شود؛ هرگز توکن خام در DB، log، exception یا audit metadata ذخیره نشود.
- هر refresh باید در تراکنش اتمیک و با قفل ردیف نشست انجام شود: اعتبارسنجی توکن/نشست، مصرف توکن قبلی، صدور refresh جدید، به‌روزرسانی hash و صدور access جدید.
- استفادهٔ مجدد از refresh token مصرف‌شده باید رویداد امنیتی `refresh_reuse_detected` ایجاد کند و نشست/خانوادهٔ مربوط را revoke کند. تست race/concurrency الزامی است.
- **نکتهٔ مهم دربارهٔ طراحی DB:** طرح فعلی `identity_sessions.previous_refresh_hash` فقط توکن قبلی را نگه می‌دارد و ممکن است reuse توکن‌های قدیمی‌تر را پس از چند rotation تشخیص ندهد. پیش از پیاده‌سازی این محدودیت را تحلیل کن. اگر برای تشخیص replay در کل عمر خانواده لازم است، کمینهٔ تغییر schema (مثلاً جدول تاریخچهٔ hash توکن‌های refresh با وضعیت used/replaced) را با migration اضافه و در گزارش/DB docs توجیه کن؛ صرفاً ادعای تشخیص کامل با نگهداری یک hash قبلی نکن.
- JWT باید الگوریتم allowlist‌شده و صریح داشته باشد؛ `alg=none` و الگوریتم دریافتی بدون allowlist ممنوع. کلید امضا اختصاصی و جدا از `SECRET_KEY`، از environment/secret manager، با حداقل طول/قدرت لازم و fail-closed در production باشد. `kid` و راهبرد قابل‌چرخش کلید را مطابق امنیت و سادگی مخزن پیاده کن؛ کلید یا مقدار نمونهٔ واقعی وارد Git نشود.
- claimهای لازم را حداقلی نگه دار: `sub`، `sid`، `iat`، `exp`، `iss`، `aud` و `jti` در صورت نیاز. اعتبارسنجی issuer/audience/expiry و نوع claimها الزامی است.
- نشست revoke/expired یا کاربر restricted نباید دسترسی معتبر بدهد. برای logout و ابطال نشست، رفتار access token باید روشن و تست‌شده باشد؛ اگر کنترل فوری revoke با بررسی DB/cache در هر درخواست لازم است، هزینه و الگو را مستند کن. به‌صورت ضمنی ادعای stateless بودن همراه با ابطال فوری نکن.
- refresh token در پاسخ فقط یک‌بار به کلاینت داده شود. عدم نشت توکن در responseهای خطا/logها رعایت شود.
- نگهداری سمت کلاینت در این milestone پیاده نمی‌شود؛ Flutter/Admin خارج از محدوده است.

## الزامات تست و امنیت
حداقل تست‌های unit/API/integration برای:
- OTP verify موفق ⇒ ایجاد دقیقاً یک نشست و صدور توکن‌ها؛ OTP ناموفق/تکراری نشست نسازد.
- JWT معتبر، منقضی، امضای نامعتبر، issuer/audience نامعتبر، الگوریتم ممنوع/نامجاز، claim ناقص.
- refresh موفق ⇒ refresh قبلی غیرقابل‌استفاده و توکن جدید معتبر.
- reuse توکن قبلی و نیز توکن‌های قدیمی‌تر پس از چند rotation ⇒ revoke مطابق سیاست خانواده و ثبت رویداد امنیتی.
- refresh با نشست revoked/expired یا کاربر suspended/banned/deactivated طبق معنای موجود و قرارداد مستند؛ اگر وضعیت `deactivated` مبهم است، رفتار موجود را حدس نزن و ابهام را گزارش کن.
- دو refresh همزمان با یک توکن ⇒ نتیجهٔ امن و قطعی؛ هیچ دو توکن جاری معتبر باقی نماند.
- logout، revoke یک نشست دیگر متعلق به همان کاربر، جلوگیری از IDOR در session listing/revocation، و ابطال access طبق قرارداد.
- عدم ذخیره/ثبت توکن خام در DB/log/error.
- secret مفقود/ضعیف در production ⇒ startup/configuration fail-closed؛ dev/test فقط با fixture/test secret غیرقابل‌استفاده در production.
- migrations از صفر و روی DB موجود، `makemigrations --check`، pytest، ruff، mypy (طبق استاندارد پروژه)، import-linter، OpenAPI validation، Docker/Compose smoke و CI.

## محدودیت‌ها و ممنوع
- فقط Backend و M2.3؛ هیچ M2.4 (RBAC)، M2.5 (audit کامل)، M2.6 (پروفایل)، M2.7 Flutter یا M2.8 Admin اجرا نشود.
- هیچ تصمیم باز دیگری را Approved نکن. P-01، P-15، P-16 و OQها همچنان باز می‌مانند.
- OQ-SMS باز است؛ Fake OTP موجود را به provider واقعی متصل نکن.
- هیچ PSP، SMS واقعی، سرویس بیرونی، storage جدید یا وابستگی سنگین غیرضروری اضافه نکن.
- قراردادها و معماری موجود را بی‌دلیل تغییر نده؛ هر تغییر schema/API را در اسناد مربوط ثبت کن.
- main را تغییر نده، PR را merge نکن، و Phase 02 را COMPLETE اعلام نکن.

## تحویل
- فقط روی `hamdanesh-phase-02-m2.3` commit و push کن.
- گزارش فارسی در `docs/reports/PHASE-02-M2.3-REPORT.md`: scope، تصمیم‌های پیاده‌سازی، فایل‌ها، migration، API/OpenAPI، تست‌ها و نتایج، محدودیت‌ها/ریسک‌ها و CI.
- `NEXT.md` و مستندات مربوط را در همین PR به‌روز کن؛ وضعیت را «M2.1/M2.2 ادغام‌شده؛ M2.3 در حال اجرا/بازبینی» ثبت کن و gateهای باز را حفظ کن.
- PR جداگانه به main باز کن؛ آن را باز نگه دار و merge نکن.
- در پایان SHA شاخه، لینک PR، وضعیت CI و تأیید عدم تغییر main را گزارش کن.
- اگر سند یا کد موجود با این دستور تعارض دارد، ابتدا شواهد را در گزارش ثبت کن و فقط مسیر امن و سازگار را اجرا کن؛ تصمیم جدید محصولی/امنیتی را خودسرانه نساز.
