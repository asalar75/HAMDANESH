# گزارش Phase 00 — HamDanesh (مستقل و ممیزی‌پذیر)

تاریخ: 2026-11-19 · شاخه: `hamdanesh-phase-00` · وضعیت: اصلاحات بازبینی انجام شد؛ **در انتظار تأیید مالک** · PR #1: https://github.com/asalar75/HAMDANESH/pull/1 (باز؛ Merge نشده)

> مرجع معتبر: `docs/DECISIONS.md`، `docs/ROADMAP.md`، `NEXT.md`؛ تاریخچه: `CHANGELOG.md`. پوشهٔ `docs/prompts/` فقط دستورهای مالک است، نه سند محصولی.

## 1. مخزن و Git
- مخزن: `asalar75/HAMDANESH`؛ `main` دست‌نخورده: `c23346d93ae011c19db9788478f64f32a731c9a3`.
- SHA کامل کامیت قبلی (از GitHub، افزودهٔ مالک «PHASE-00-FINAL-AUDIT-FOLLOWUP»): `a3c24ae906f2e264b8217271553ea742c308c258`.
- کامیت این دور بالای آن است. SHA آن به‌دلیل خودارجاعی داخل فایل نوشته نمی‌شود؛ مرجع قابل‌دسترسی: head شاخه/PR #1 (`gh api repos/asalar75/hamdanesh/pulls/1 --jq .head.sha`) یا https://github.com/asalar75/HAMDANESH/commits/hamdanesh-phase-00
- شاخه نسبت به `main`: فقط مستندات (۱۷ فایل، همه `.md`)؛ بدون فایل اجرایی. بدون force-push و بدون بازنویسی تاریخچه.

## 2. فایل‌های ایجادشده / اصلاح‌شده
- ایجاد (Phase 00): `CLAUDE.md`, `CHANGELOG.md`, `NEXT.md`, `docs/{SRS,ARCHITECTURE,DATABASE,API,SECURITY,ROADMAP,DECISIONS,TESTING,DEPLOYMENT}.md`, همین گزارش.
- افزودهٔ مالک: `docs/prompts/FINAL-PHASE-00-REVISION.md`, `docs/prompts/PHASE-00-REVIEW-FIXES.md`, `docs/prompts/PHASE-00-FINAL-AUDIT-FOLLOWUP.md`. ایجاد در این دور: `docs/qa/PHASE-00-QC.md`.
- اصلاح در این دور: `NEXT.md`, `CHANGELOG.md`, `docs/DATABASE.md`, `docs/DECISIONS.md`, این گزارش.

## 3. تصمیم‌ها (شمارش از `docs/DECISIONS.md`)
| مورد | تعداد | شناسه‌ها |
|---|---|---|
| D قطعی | 22 | D-01..D-22 |
| P تأییدشده | 6 | P-02, 03, 04, 05, 12, 13 |
| P پیشنهادی | 11 | P-01, 06, 07, 08, 09, 10, 11, 14, 15, 16, 17 |
| OQ باز | 24 | OQ-LEGAL, -PAY, -PRIVACY, -CONTENT, OQ-IDV, 01, 04, SMS, PSP, PUSH, RTC, HOST, STORE, AI, E2EE, CAL, BRAND, ORG, REG, MON, 06, 07, 09, PSP-UNIT |
| OQ حل‌شده | 4 | OQ-02, 03, 05, 08 |

- **OQ-09 باز است** (بخش 4): کد ارز `IRT` **تأییدنشده** است. D-19 فقط تومان صحیح و پسوند `_toman` را قطعی می‌کند. هیچ default/CHECK ارزی قطعی نیست و API فیلد `currency` منتشر نمی‌کند.
- **OQ-SMS باز است:** تحویل OTP ورود جدا از D-21 (که فقط اعلان را پوشش می‌دهد) است.
- P-17 همچنان پیشنهادی است.

## 4. ستون `currency` (OQ-09) — محدودیت/نیازمند تصمیم مالک
- **۱۸ جدول** ستون `currency` دارند.
  - **۱۱ جدول MVP:** `experts_services`, `booking_bookings`, `consultations_consultations`, `payments_orders`, `payments_payments`, `payments_refunds`, `payments_invoices`, `ledger_accounts`, `ledger_lines`, `wallet_wallets`, `wallet_withdrawal_requests`.
  - **۷ جدول آینده 🔜:** `subscriptions_plans`, `learning_courses`, `learning_webinars`, `organizations_services`, `projects_projects`, `projects_bids`, `projects_contracts`.
- UQ دو جدول (`ledger_accounts`, `wallet_wallets`) و CHECK برابری ارز در `ledger_lines` به آن وابسته‌اند.
- **وضعیت طرح:** ستون در `DATABASE.md` «⏸ معلق OQ-09» علامت خورده؛ مقدار/default/CHECK/NOT NULL قطعی نیست. **طرح مالی دیتابیس تا تصمیم مالک برای پیاده‌سازی/مهاجرت ناقص است** (نه PASS بی‌قید).
- **گزینه‌ها (تصمیم نشده؛ جزئیات و پیامد در `NEXT.md` §3.5):** A) حذف موقت ستون از مدل MVP (پیشنهاد دستیار؛ ۱۱ جدول متأثر)؛ B) nullable موقت (۱۱)؛ C) توقف طراحی نهایی جداول مالی (۱۱؛ مانع Phase 03/05/06).
- `IRT` تأییدنشده است؛ D-19 (تومان صحیح، `_toman`) قطعی و بدون تغییر.

## 5. جدول نتایج بررسی (بازاجرا در این دور)
دامنه: `README.md`, `CLAUDE.md`, `CHANGELOG.md`, `NEXT.md`, `docs/*.md`, گزارش؛ لینک‌ها و ID روی `docs/prompts` هم. متن کامل اسکریپت و فرمان‌ها: `docs/qa/PHASE-00-QC.md`. اسکریپت قبلاً **موقت/محلی خارج از مخزن** بود. شاهد = خروجی همین اجرا.

| بررسی | نتیجه | شاهد (خروجی اجرا) |
|---|---|---|
| لینک‌های داخلی | PASS | `LINKS_BAD 0` |
| تعریف شناسه‌های D/P/OQ | PASS | `UNDEFINED_IDS []` |
| شمارش تصمیم‌ها | PASS | `D 22, P_approved 6, P_proposed 11, OQ_open 24, OQ_resolved 4` (مطابق بخش 3) |
| UUIDv7 | PASS | `UUIDV7_FILES`: فقط CHANGELOG, CLAUDE, NEXT, DECISIONS, این گزارش (ذکر نفی/تاریخچه؛ بازبینی متنی خطوط) |
| `IRT` بدون برچسب تأییدنشده | PASS | `IRT_UNFLAGGED []` (CHANGELOG تاریخی و این گزارش مستثنا) |
| CHECK/default قطعی `IRT` | PASS | `IRT_CHECK_OR_DEFAULT 0` |
| ستون `currency` NN قطعی | PASS | `CURRENCY_ROWS_NN_DEFINITE 0`؛ ۱۱ ردیف «⏸» با `grep -n 'currency | char(3)'` |
| بازار پروژه‌ها فقط 🔜 | PASS | `grep` سرتیتر §19 DATABASE و §9.9 API: هر دو «🔜 پس از MVP» |
| اسکن الگوی راز | PASS (محدود) | grep: 0 مورد؛ جایگزین `gitleaks` نیست |
| فایل غیر Markdown | PASS | `find`: 0 |
| سازگاری معنایی D-18..D-22 بین اسناد | NOT VERIFIED | بازبینی دستی؛ خروجی خودکار ندارد |
| Push/SMS در MVP | NOT VERIFIED | grep انجام شد؛ تنها مورد باقی‌مانده (SRS FR-BOOK-04) نفی است؛ تفسیر دستی |
| جهت وابستگی 05/06 | NOT VERIFIED | خواندن دستی ROADMAP؛ خودکار نیست |
| تست محصولی، PostgreSQL، مهاجرت، CI، gitleaks، pip-audit | NOT RUN | کد/زیرساخت وجود ندارد |
| بازبینی حقوقی | NOT RUN | OQ-LEGAL* باز است |

FAIL: ندارد. این کنترل‌ها **جایگزین** اجرای PostgreSQL، تست مهاجرت، CI واقعی، تست محصولی یا بررسی حقوقی نیستند؛ درستی فنی/حقوقی بازبینی نشده.

## 6. موارد عمداً باز
OQ-09، OQ-SMS و سایر OQ بخش 3؛ P پیشنهادی بخش 3؛ نسخه‌های دقیق Python/Django/PostgreSQL/Redis در Phase 01 تعیین می‌شود.

## 7. مرحلهٔ بعد
Phase 01 در `NEXT.md` آماده است و **شروع نشده**؛ PR #1 **Merge نشده**. فقط با دستور صریح و جدید مالک.
