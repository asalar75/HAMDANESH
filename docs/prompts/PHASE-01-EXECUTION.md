# PHASE 01 — Backend Foundation, Docker, PostgreSQL & CI

> دستور اجرایی مالک برای Claude. فقط Phase 01 را انجام بده؛ پس از تکمیل معیارهای پذیرش، PR را باز کن و متوقف شو. Merge نکن و Phase 02 را شروع نکن.

## 0) پیش‌بررسی اجباری

1. ابتدا `CLAUDE.md`، `NEXT.md`، `docs/DECISIONS.md`، `docs/ARCHITECTURE.md`، `docs/API.md`، `docs/DEPLOYMENT.md` و `docs/TESTING.md` را از شاخهٔ `main` بخوان.
2. تأیید کن PR شمارهٔ 1 مربوط به Phase 00 ادغام شده است و شاخهٔ فعلی `hamdanesh-phase-01` از `main` منشعب شده است.
3. وضعیت Git را بررسی کن. هیچ تغییری روی `main` انجام نده؛ تمام تغییرات فقط روی `hamdanesh-phase-01`.
4. اگر شاخه از آخرین `main` نیست، فایل‌ها یا تصمیم‌ها با NEXT تعارض دارند، یا دسترسی لازم موجود نیست، متوقف شو و گزارش دقیق بده؛ حدس نزن و تاریخچه را بازنویسی نکن.
5. قبل از انتخاب نسخهٔ Python، Django، PostgreSQL و Redis، نسخه‌های پشتیبانی‌شدهٔ روز را از مستندات رسمی بررسی کن. نسخه‌های پایدار و سازگار را انتخاب و دلیل/منبع/تاریخ بررسی را در `docs/DECISIONS.md` ثبت کن. نسخهٔ حدسی یا منسوخ انتخاب نکن.

## 1) محدوده و ممنوعیت‌ها

هدف: ساخت زیرساخت پایهٔ قابل‌اجرا برای Backend، محیط توسعهٔ محلی، API پایه، Idempotency، Outbox و CI.

- معماری Modular Monolith و ساختار monorepo مصوب حفظ شود.
- تصمیم‌های D-18 تا D-23 و P-02/P-03/P-04/P-05/P-12/P-13 الزام‌آورند.
- UUID فقط UUIDv4؛ زمان ذخیره‌شده UTC؛ مبلغ فقط integer تومان با نام صریح `*_toman` و بدون float.
- در این فاز هیچ ماژول دامنه‌ای مانند identity، experts، bookings، consultations، payments، wallet یا notifications ساخته نشود.
- هیچ جدول مالی، درگاه پرداخت، PSP، SMS/OTP provider، Push provider، تماس خارجی پولی یا سرویس production فعال نشود.
- بازار پروژه‌ها و جدول/API آن در MVP ساخته نشود.
- هیچ راز واقعی، فایل `.env` واقعی، دادهٔ شخصی یا کلید در مخزن/لاگ قرار نگیرد؛ فقط مقادیر ساختگی در `.env.example`.
- هیچ فایل یا تاریخچه‌ای حذف/بازنویسی نشود. از force-push استفاده نکن.
- فناوری مصوب را تغییر نده؛ اگر مانع فنی واقعی وجود داشت، متوقف شو و پیشنهاد مستند ارائه کن.

## 2) پیاده‌سازی

### 2.1 اسکلت Django

در `backend/` ایجاد کن:
- `manage.py`
- پروژهٔ `config` با تنظیمات تفکیک‌شدهٔ `base`, `dev`, `test`, `prod`
- پیکربندی ASGI و WSGI
- `apps/common` برای اجزای مشترک
- ساختار تست‌ها و تنظیمات اجرای قابل‌تکرار

تنظیمات حساس باید از environment خوانده شوند. تنظیمات توسعه نباید ناخواسته در production فعال شوند. `DEBUG`، `ALLOWED_HOSTS`، CORS/CSRF و تنظیمات امنیتی را صریح و امن پیکربندی کن.

### 2.2 کیفیت کد و وابستگی‌ها

- `backend/pyproject.toml` با وابستگی‌های حداقلی و نسخه‌های قابل‌بازتولید.
- Ruff برای lint و format؛ mypy به‌صورت تدریجی و واقع‌بینانه؛ pre-commit.
- `import-linter` برای enforce کردن مرزهای معماری.
- وابستگی‌های بلااستفاده یا تکراری اضافه نکن.
- `pip-audit` در CI اجرا شود و شکست/هشدار آن شفاف گزارش شود؛ آسیب‌پذیری را با خاموش‌کردن اسکن پنهان نکن.

### 2.3 Docker و محیط محلی

ایجاد کن:
- `deploy/docker/Dockerfile.backend`
- `deploy/compose/compose.dev.yml`
- `.env.example`
- `.gitignore`

Compose توسعه باید حداقل PostgreSQL، Redis و MinIO سازگار با S3 را داشته باشد؛ همچنین backend و در صورت نیاز Celery worker/beat برای نمونهٔ outbox. healthcheck، volume پایدار، شبکه و وابستگی سرویس‌ها را درست تعریف کن. پورت‌ها و credentialهای توسعه فقط محلی و ساختگی باشند. Dockerfile تا حد ممکن multi-stage، non-root و مناسب build قابل‌تکرار باشد.

### 2.4 مدل پایه و migration

- مدل پایه با UUIDv4 و فیلدهای `created_at` و `updated_at`.
- migration اولیه برای فعال‌سازی `pgcrypto`، `pg_trgm` و `btree_gist` روی PostgreSQL واقعی.
- migration باید از دیتابیس خالی اجرا شود و در اجرای مجدد وضعیت سالم داشته باشد.
- از SQLite به‌عنوان جایگزین تست‌های PostgreSQL یا اثبات سازگاری migration استفاده نکن.

### 2.5 API پایه

- DRF و `drf-spectacular` برای OpenAPI.
- نسخه‌بندی و مسیر پایه مطابق `docs/API.md`.
- قالب خطا و pagination مطابق قرارداد مستندشده.
- middleware برای `X-Request-ID` با رفتار معتبر برای درخواست ورودی و تولید شناسه در صورت فقدان.
- endpointهای `/api/v1/health/live` و `/api/v1/health/ready`. readiness باید اتصال واقعی به dependencyهای لازم را بررسی کند و جزئیات محرمانه را افشا نکند.
- schema تولیدشده باید با endpointها و پاسخ‌های واقعی تطبیق داشته باشد.

### 2.6 Idempotency و Outbox

در `apps/common`:
- مدل `common_idempotency_keys` با uniqueness و محدودهٔ مناسب کلید، ذخیرهٔ fingerprint درخواست و نتیجهٔ قابل‌بازپخش.
- سرویس/دکوراتور Idempotency با رفتار اتمیک و امن در درخواست‌های همزمان.
- رفتار کلید تکراری با payload یکسان باید نتیجهٔ قبلی را بازگرداند؛ payload متفاوت باید پاسخ تعارض مشخص بدهد.
- مدل `common_outbox_events` با ثبت رویداد در همان تراکنش business operation، وضعیت پردازش، شمار تلاش و زمان‌های لازم.
- سرویس انتشار/claim/retry با جلوگیری از پردازش همزمان ناخواسته و بدون از دست رفتن رویداد.
- یک task نمونه با Celery/Redis برای پردازش outbox؛ Celery زیرساخت آماده باشد، نه اجبار به async کردن همهٔ عملیات.
- هیچ event واقعی دامنه‌ای خارج از محدودهٔ Phase 01 ایجاد نکن.

### 2.7 قواعد مبلغ

- ابزار مشترک برای اعتبارسنجی مبلغ تومان صحیح.
- float و مقدار اعشاری رد شود؛ مقدار نامعتبر/منفی مطابق قرارداد صریح مدیریت شود.
- نام فیلدها و متغیرهای مبلغ پسوند `_toman` داشته باشند.
- در OpenAPI توضیح واحد «تومان» درج شود.
- هیچ تبدیل ریال/تومان یا Adapter درگاه در این فاز ساخته نشود.

### 2.8 CI

فایل `.github/workflows/ci.yml` ایجاد کن و حداقل این مراحل را اجرا کن:
1. نصب وابستگی‌ها و cache امن.
2. Ruff lint و format check.
3. تست‌ها روی PostgreSQL و Redis واقعیِ سرویس CI.
4. `import-linter`.
5. `pip-audit`.
6. `gitleaks` با `--redact`؛ هیچ secret در خروجی چاپ نشود.
7. build کردن Docker image.

نسخهٔ actionها را به نسخه‌های پایدار pin کن؛ مجوزهای workflow را حداقلی نگه دار. خطاهای واقعی را با `continue-on-error` یا حذف مرحله پنهان نکن.

## 3) تست‌های الزامی

### Unit
- اعتبارسنجی مبلغ: integer معتبر، رد float/decimal، مقادیر منفی و ورودی نامعتبر.
- قالب پاسخ خطا و pagination.
- `X-Request-ID`: ورودی معتبر، ورودی نامعتبر/غایب و پاسخ.
- Idempotency: کلید جدید، تکرار با payload یکسان، payload متفاوت و درخواست همزمان.
- Outbox: ثبت، claim، موفقیت، retry و جلوگیری از پردازش تکراری.

### Integration
- اجرای تمام migrationها از دیتابیس PostgreSQL خالی.
- بررسی extensionهای لازم.
- ثبت outbox در همان تراکنش؛ rollback باید هم عملیات و هم رویداد را rollback کند.
- انتشار و retry رویداد با Celery/Redis.
- health readiness در حالت سالم و dependency قطع‌شده.

### API / Contract
- بررسی live و ready.
- بررسی request ID.
- تولید OpenAPI و تطبیق قرارداد خطا، pagination و health.
- بررسی اینکه API یا schema، فیلد currency یا واحد پول تأییدنشده را وارد MVP نکرده باشد.

هیچ تستی را صرفاً به‌دلیل دشواری حذف یا skip نکن. اگر ابزار/محیطی در دسترس نیست، آن تست را NOT RUN گزارش کن و ادعای PASS نداشته باش.

## 4) مستندات

فقط اسناد موجود را به‌روز کن؛ فایل تکراری نساز:
- `README.md`: راه‌اندازی محلی، پیش‌نیازها، دستورات، پورت‌ها و عیب‌یابی.
- `docs/DEPLOYMENT.md`: محیط توسعهٔ محلی و متغیرهای محیطی.
- `docs/TESTING.md`: اجرای تست‌ها و CI.
- `docs/DECISIONS.md`: نسخه‌های انتخابی و تصمیم‌های جدید همراه با منبع/تاریخ؛ موارد پیشنهادی را Approved معرفی نکن.
- `CHANGELOG.md`: تغییرات Phase 01.
- `NEXT.md`: وضعیت Phase 01 را فقط پس از تکمیل واقعی ثبت کن؛ Phase 02 را صرفاً برنامه‌ریزی‌شده و منتظر تأیید مالک نگه دار.

## 5) معیارهای پذیرش قطعی

تمام موارد زیر باید واقعاً تأیید شوند:
1. راه‌اندازی با دستور مستند `docker compose` موفق باشد؛ backend و dependencyها healthy شوند.
2. `/api/v1/health/live` و `/api/v1/health/ready` پاسخ صحیح بدهند.
3. تمام migrationها از PostgreSQL خالی اجرا شوند.
4. تست‌های unit، integration و API سبز باشند.
5. CI کامل سبز باشد: Ruff، تست PostgreSQL/Redis، import-linter، pip-audit، gitleaks و Docker build.
6. OpenAPI با `drf-spectacular` تولید شود و با `docs/API.md` تناقض نداشته باشد.
7. هیچ secret واقعی، `.env` واقعی یا دادهٔ واقعی در Git نباشد.
8. مرزهای معماری با import-linter enforce شوند.
9. هیچ ماژول دامنه یا قابلیت خارج از محدودهٔ Phase 01 ساخته نشده باشد.
10. اسناد با کد و رفتار واقعی هم‌خوان باشند.

## 6) تحویل و توقف

- تمام تغییرات را فقط روی `hamdanesh-phase-01` commit کن.
- گزارش نهایی ۱۰‌بندی مطابق `CLAUDE.md` تهیه کن: مخزن/شاخه، فایل‌های ایجادشده، فایل‌های اصلاح‌شده، تصمیم‌ها، موارد باز، بررسی‌ها، نتایج واقعی تست، وضعیت Git، لینک PR، مرحلهٔ بعد.
- یک PR از `hamdanesh-phase-01` به `main` باز کن؛ عنوان و توضیح دقیق، شامل PASS/FAIL/NOT RUN و محدودیت‌ها.
- PR را Merge نکن، `main` را تغییر نده و Phase 02 را شروع نکن.
- پس از ایجاد PR و ثبت گزارش، کاملاً متوقف شو و منتظر بازبینی و تأیید مالک بمان.
- اگر معیار پذیرش برآورده نشد، PR را به‌عنوان تکمیل‌شده معرفی نکن؛ وضعیت ناقص و موانع را دقیق گزارش کن و متوقف شو.
