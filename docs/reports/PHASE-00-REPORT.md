# گزارش Phase 00 — HamDanesh (مستقل و ممیزی‌پذیر)

تاریخ: 2026-11-19 · شاخه: `hamdanesh-phase-00` · وضعیت: اصلاحات بازبینی انجام شد؛ **در انتظار تأیید مالک** · PR #1: https://github.com/asalar75/HAMDANESH/pull/1 (باز؛ Merge نشده)

> مرجع معتبر: `docs/DECISIONS.md`، `docs/ROADMAP.md`، `NEXT.md`؛ تاریخچه: `CHANGELOG.md`. پوشهٔ `docs/prompts/` فقط دستورهای مالک است، نه سند محصولی.

## 1. مخزن و Git
- مخزن: `asalar75/HAMDANESH`؛ `main` دست‌نخورده: `c23346d93ae011c19db9788478f64f32a731c9a3`.
- SHA کامل کامیت قبلی (از GitHub، افزودهٔ مالک «PHASE-00-CURRENCY-MVP-DECISION»): `089065853ec1f7994504852165221b0b511a3aa5`.
- کامیت این دور بالای آن است. SHA آن به‌دلیل خودارجاعی داخل فایل نوشته نمی‌شود؛ مرجع: head شاخه/PR #1 (`gh api repos/asalar75/hamdanesh/pulls/1 --jq .head.sha`) یا https://github.com/asalar75/HAMDANESH/commits/hamdanesh-phase-00
- نسبت به `main`: فقط مستندات (`.md`)؛ بدون فایل اجرایی. بدون force-push و بدون بازنویسی تاریخچه.

## 2. فایل‌های ایجادشده / اصلاح‌شده
- ایجاد (Phase 00): `CLAUDE.md`, `CHANGELOG.md`, `NEXT.md`, `docs/{SRS,ARCHITECTURE,DATABASE,API,SECURITY,ROADMAP,DECISIONS,TESTING,DEPLOYMENT}.md`, این گزارش، `docs/qa/PHASE-00-QC.md`.
- افزودهٔ مالک: `docs/prompts/*` (دستورها؛ نه سند محصولی).
- اصلاح در این دور (D-23): `docs/DATABASE.md`, `docs/DECISIONS.md`, `docs/API.md`, `docs/ARCHITECTURE.md`, `NEXT.md`, `CHANGELOG.md`, `docs/qa/PHASE-00-QC.md`, این گزارش. `ROADMAP.md`/`SRS.md`/`TESTING.md`: ارجاع ناسازگاری یافت نشد (`grep currency` خالی).

## 3. تصمیم‌ها (شمارش از `docs/DECISIONS.md`)
| مورد | تعداد | شناسه‌ها |
|---|---|---|
| D قطعی | 23 | D-01..D-23 |
| P تأییدشده | 6 | P-02, 03, 04, 05, 12, 13 |
| P پیشنهادی | 11 | P-01, 06, 07, 08, 09, 10, 11, 14, 15, 16, 17 |
| OQ باز | 24 | OQ-LEGAL, -PAY, -PRIVACY, -CONTENT, OQ-IDV, 01, 04, SMS, PSP, PUSH, RTC, HOST, STORE, AI, E2EE, CAL, BRAND, ORG, REG, MON, 06, 07, 09, PSP-UNIT |
| OQ حل‌شده | 4 | OQ-02, 03, 05, 08 |

- **OQ-09 باز است** (بخش 4): کد ارز `IRT` **تأییدنشده** است. D-19 فقط تومان صحیح و پسوند `_toman` را قطعی می‌کند. هیچ default/CHECK ارزی قطعی نیست و API فیلد `currency` منتشر نمی‌کند.
- **OQ-SMS باز است:** تحویل OTP ورود جدا از D-21 (که فقط اعلان را پوشش می‌دهد) است.
- P-17 همچنان پیشنهادی است.

## 4. ستون `currency` — تصمیم مالک (D-23، گزینه A)
- **تصمیم گرفته‌شده:** ستون `currency` از **۱۱ جدول MVP** حذف شد: `experts_services`, `booking_bookings`, `consultations_consultations`, `payments_orders`, `payments_payments`, `payments_refunds`, `payments_invoices`, `ledger_accounts`, `ledger_lines`, `wallet_wallets`, `wallet_withdrawal_requests`. UQ دو جدول (`ledger_accounts`, `wallet_wallets`) و ارجاع‌های inline و توضیح ترازبندی دفترکل بدون ارز شد. هیچ default/CHECK/کد ارز جدیدی اضافه نشد.
- **همچنان باز (OQ-09):** کد ارز (`IRT` تأییدنشده)، وضعیت **۷ جدول آینده** (`subscriptions_plans`, `learning_courses`, `learning_webinars`, `organizations_services`, `projects_projects`, `projects_bids`, `projects_contracts`) که `currency` را نگه داشته‌اند، و ارز در API (در MVP منتشر نمی‌شود).
- D-19 بدون تغییر: تومان صحیح، `_toman`.

## 5. جدول نتایج بررسی (بازاجرا در این دور)
دامنه: `README.md`, `CLAUDE.md`, `CHANGELOG.md`, `NEXT.md`, `docs/*.md`, گزارش؛ لینک/ID روی `docs/prompts` هم. متن اسکریپت و فرمان‌ها: `docs/qa/PHASE-00-QC.md` (اسکریپت فایل موقت خارج از مخزن بود). شاهد = خروجی همین اجرا.

| بررسی | نتیجه | شاهد |
|---|---|---|
| لینک‌های داخلی | PASS | `LINKS_BAD 0` |
| تعریف شناسه‌های D/P/OQ | PASS | `UNDEFINED_IDS []` |
| شمارش تصمیم‌ها | PASS | `D 23, P_approved 6, P_proposed 11, OQ_open 24, OQ_resolved 4` |
| `currency` از دقیقاً ۱۱ جدول MVP حذف شده | PASS | `MVP_TABLES_WITH_CURRENCY [] of 11` |
| ۷ جدول آینده `currency` را نگه داشته‌اند | PASS | `FUTURE_TABLES_WITH_CURRENCY 7 of 7` |
| نام فیلدهای `_toman` تغییر نکرده | PASS | `TOMAN_NAMES_PREV_VS_NOW 12 12 diff []` (مقایسه با کامیت قبلی) |
| `IRT` بدون برچسب تأییدنشده / CHECK/default | PASS | `IRT_UNFLAGGED []`, `IRT_CHECK_OR_DEFAULT 0` |
| ردیف `currency NN` قطعی | PASS | `CURRENCY_ROWS_NN_DEFINITE 0` |
| UUIDv7 | PASS | فقط ذکر نفی/تاریخچه در CHANGELOG, CLAUDE, NEXT, DECISIONS, این گزارش |
| API ارز منتشر نمی‌کند | NOT VERIFIED | `grep currency docs/API.md` فقط متن توضیح بند پول؛ نمونه‌های JSON بازبینی دستی شد، خودکار نیست |
| تعارض بین DATABASE/API/DECISIONS/NEXT/ROADMAP | NOT VERIFIED | جستجوی `grep` سراسری `currency` انجام شد؛ تفسیر دستی |
| بازار پروژه‌ها فقط 🔜 | NOT VERIFIED | در این دور بازاجرا نشد؛ آخرین بار دور قبل با `grep` سرتیتر PASS شد |
| اسکن الگوی راز / فایل غیر Markdown | PASS (محدود) | grep: 0؛ `find` غیر `.md`: 0؛ جایگزین `gitleaks` نیست |
| سازگاری معنایی کلی، Push/SMS، وابستگی 05/06 | NOT VERIFIED | بازبینی دستی؛ خودکار نیست |
| تست محصولی، PostgreSQL، مهاجرت، CI، gitleaks، pip-audit | NOT RUN | کد/زیرساخت وجود ندارد |
| بازبینی حقوقی | NOT RUN | OQ-LEGAL* باز است |

FAIL: ندارد. این کنترل‌ها متن مستندات را بررسی می‌کنند، **نه تست اجرایی**، و جایگزین PostgreSQL، تست مهاجرت، CI، تست محصولی یا بررسی حقوقی نیستند.

## 6. موارد عمداً باز
OQ-09، OQ-SMS و سایر OQ بخش 3؛ P پیشنهادی بخش 3؛ نسخه‌های دقیق Python/Django/PostgreSQL/Redis در Phase 01 تعیین می‌شود.

## 7. مرحلهٔ بعد
Phase 01 در `NEXT.md` آماده است و **شروع نشده**؛ PR #1 **Merge نشده**. فقط با دستور صریح و جدید مالک.
