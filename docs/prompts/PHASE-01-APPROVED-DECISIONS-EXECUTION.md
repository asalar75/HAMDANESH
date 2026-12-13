# دستور Claude — اجرای مصوبات مالک P-18 تا P-22 و بستن موارد باز Phase 01

**مخزن:** `asalar75/HAMDANESH`  
**شاخهٔ مجاز:** `hamdanesh-phase-01`  
**مصوبهٔ مرجع:** `docs/DECISIONS.md`، بخش «مصوبات مالک — 2026-12-12 (P-18 تا P-22)»  
**Commit ثبت مصوبات:** `618a0ab68e37d9c227a61ca74bdd289809c7da27`

## دستور قطعی

مالک اجرای تصمیم‌های P-18 تا P-22 را تأیید کرده است. متن کامل و قیدهای هر تصمیم در `docs/DECISIONS.md` مرجع است؛ همان را دقیق اجرا کن و گزینهٔ جایگزین انتخاب نکن.

## 1. پیش‌بررسی

- branch و HEAD را بررسی کن؛ فقط `hamdanesh-phase-01`.
- `git status` و تغییرات محلی را بررسی کن؛ هیچ تغییر کاربر را overwrite/discard نکن.
- مصوبات P-18..P-22، گزارش Phase 01، Compose، CI، Outbox service/tests، lockfiles و مستندات را بخوان.
- اگر ساختار/HEAD با انتظار متفاوت است، تطبیق بده و reset نکن.

## 2. P-18 — poison message

- `OUTBOX_MAX_ATTEMPTS` باید crashهای worker را هم پوشش دهد، نه فقط exception handler.
- وقتی رخداد پس از تعداد تلاش مجاز دوباره claim می‌شود، به‌شکل اتمیک و ownership-safe به `failed` منتقل شود و دیگر claim نشود.
- آخرین خطا، attempt count و اطلاعات لازم برای بررسی/رسیدگی حفظ شود؛ پیام بی‌صدا حذف نشود.
- race بین دو worker و worker قدیمی پس از lease loss را پوشش بده.
- تست‌های واقعی PostgreSQL/Redis برای crash مکرر، مرز دقیق سقف، عدم claim پس از failed و رقابت workerها بنویس. تست mutation باید نشان دهد حذف guard یا سقف، تست را fail می‌کند.
- رفتارهای retry/backoff موجود را نشکن؛ اگر ناسازگاری قرارداد وجود دارد مستند کن.

## 3. P-19 — حذف MinIO از Compose توسعه Phase 01

- سرویس MinIO و وابستگی‌های مختص آن را از `deploy/compose/compose.dev.yml` حذف کن؛ متغیرهای محیطی و مستندات بلااستفاده را پاک/اصلاح کن.
- MinIO را از smoke test و health/dependency matrix حذف کن.
- هیچ image خصوصی، fork، build از سورس، سرویس S3 جایگزین یا سرویس پولی اضافه نکن.
- اگر اسناد معماری به S3-compatible storage برای فاز آینده اشاره دارند، آن قرارداد/نیاز آینده را حفظ کن و صریح بنویس که در Phase 01 سرویس object storage محلی provision نمی‌شود.
- بررسی کن حذف MinIO هیچ import/runtime dependency پنهان را نشکسته باشد.

## 4. P-20 — Redis 8.2 LTS

- Redis را از 8.4 به شاخهٔ LTS یعنی **8.2** منتقل کن؛ patch دقیق را با منبع رسمی در لحظهٔ اجرا بررسی کن. مقدار مبنای مصوبه 8.2.13 است؛ اگر patch امنیتی رسمی جدیدتری در 8.2 منتشر شده، جدیدترین patch را انتخاب و ثبت کن.
- tag باید دقیق باشد؛ از `latest` یا شناسهٔ شناور استفاده نکن.
- همهٔ محل‌های تعریف Redis (Compose، CI services، docs، smoke script) را یکسان کن.
- تست کامل unit/integration/api، outage/recovery، Outbox و Compose smoke را روی نسخهٔ جدید اجرا کن.
- سازگاری Celery/Kombu/redis-py و رفتار lock/lease را بررسی کن. هیچ‌گاه فقط به خاطر سبز شدن CI تست را تضعیف نکن.

## 5. P-21 — ارتقای زنجیرهٔ CI

- `actions/checkout` را به release رسمی v7.0.1 و `actions/setup-python` را به v7.1.0 ارتقا بده.
- هر Action را به **commit SHA کامل** pin کن؛ SHA را از release/tag رسمی تأییدشده بگیر و امضای release را بررسی کن. از SHA ناقص یا حدسی استفاده نکن.
- Gitleaks را به v8.30.1 ارتقا بده و نسخه و digest معماری‌های مورد استفاده را pin کن؛ `--redact --exit-code 1` حفظ شود.
- حداقل مجوزهای GITHUB_TOKEN و رفتار checkout برای PRهای fork را بازبینی کن؛ هیچ دسترسی غیرضروری اضافه نکن.
- CI را اجرا کن و سازگاری runner با Node 24 را اثبات کن.

## 6. P-22 — uv برای lockfile

- uv را به‌عنوان ابزار تولید lockfile حفظ کن؛ `pip-tools` یا `pip freeze` جایگزین نکن.
- نسخهٔ دقیق uv مورد استفاده را در فایل tooling مناسب و مستندات pin کن.
- فرمان بازتولید lockfileهای prod/dev با hash را ثبت کن.
- lockfileها را از ورودی‌های پروژه clean و قابل تکرار بازتولید کن؛ diff را بررسی کن.
- نصب اجرایی همچنان با pip و `--require-hashes` انجام شود؛ uv وارد Docker runtime یا image تولیدی نشود.
- clean install، `pip check`، pip-audit و CI را دوباره اجرا کن.

## 7. مستندات و دروازهٔ نهایی

- `docs/DECISIONS.md` مصوبات را Approved نگه دارد؛ انتخاب نسخهٔ واقعی Redis و SHAهای Actionها را با مقدار و منبع قطعی ثبت کن.
- `docs/reports/PHASE-01-REPORT.md`، `docs/qa/PHASE-01-ENV-CHECKLIST.md`، `CHANGELOG.md` و اسناد Compose/Deployment را به‌روز کن.
- هر معیار را PASS/FAIL/BLOCKED/NOT RUN ثبت کن و برای PASS شاهد واقعی شامل commit، run، نسخه و فرمان بیاور.
- پس از تغییرات، تمام jobهای CI و Compose smoke را روی آخرین commit کد اجرا کن.
- اگر registry/شبکه/runner یا منبع رسمی مانع شد، دقیقاً BLOCKED ثبت کن؛ ادعای PASS نکن.
- Phase 01 فقط وقتی COMPLETE است که همهٔ معیارهای اجباری PASS باشند.

## محدودیت‌ها

- فقط `hamdanesh-phase-01`.
- `main` را تغییر نده؛ merge، rebase اجباری یا force-push نکن.
- PR نساز و merge نکن.
- Phase 02 و هر ماژول دامنه‌ای را شروع نکن.
- P-17، OQها و تصمیم‌های قطعی قبلی را تغییر نده.
- هیچ secret یا سرویس پولی/خارجی واقعی ایجاد نکن.
- تغییرات را کوچک و مرتبط نگه دار؛ فقط روی همین branch commit کن.

## پایان کار

گزارش کوتاه و دقیق شامل commitهای کد و مستندات، نتیجهٔ CI، وضعیت هر P-18..P-22، معیارهای باقی‌مانده و اقدام لازم مالک ارائه کن. سپس متوقف شو و برای ساخت PR منتظر دستور مالک بمان.
