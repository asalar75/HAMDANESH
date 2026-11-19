# گزارش Phase 00 — HamDanesh (مستقل و ممیزی‌پذیر)

تاریخ: 2026-11-19 · شاخه: `hamdanesh-phase-00` · وضعیت: اصلاحات بازبینی انجام شد؛ **در انتظار تأیید مالک** · PR #1: https://github.com/asalar75/HAMDANESH/pull/1 (باز؛ Merge نشده)

> مرجع معتبر: `docs/DECISIONS.md`، `docs/ROADMAP.md`، `NEXT.md`؛ تاریخچه: `CHANGELOG.md`. پوشهٔ `docs/prompts/` فقط دستورهای مالک است، نه سند محصولی.

## 1. مخزن و Git
- مخزن: `asalar75/HAMDANESH`. `main` دست‌نخورده: `c23346d93ae011c19db9788478f64f32a731c9a3`.
- آخرین کامیت پیش از اصلاحات این دور (از GitHub): `dc4b77526bcdc53cf458d31df7c1d868f20c1277` («docs: add Phase 00 review fixes»، افزودهٔ مالک).
- کامیت این دور بالای آن ثبت می‌شود؛ SHA آن به‌دلیل خودارجاعی در همین فایل نوشته نمی‌شود و همان **head شاخه/PR #1** در GitHub است (`gh api repos/asalar75/hamdanesh/pulls/1 --jq .head.sha`).
- شاخه نسبت به `main`: فقط مستندات (۱۶ فایل، همه `.md`)؛ هیچ فایل اجرایی ندارد. بدون force-push و بدون بازنویسی تاریخچه.

## 2. فایل‌های ایجادشده / اصلاح‌شده
- ایجاد (Phase 00): `CLAUDE.md`, `CHANGELOG.md`, `NEXT.md`, `docs/{SRS,ARCHITECTURE,DATABASE,API,SECURITY,ROADMAP,DECISIONS,TESTING,DEPLOYMENT}.md`, همین گزارش.
- افزودهٔ مالک: `docs/prompts/FINAL-PHASE-00-REVISION.md`, `docs/prompts/PHASE-00-REVIEW-FIXES.md`.
- اصلاح در این دور: `README.md`, `NEXT.md`, `CHANGELOG.md`, `docs/DATABASE.md`, `docs/API.md`, `docs/DECISIONS.md`, این گزارش.

## 3. تصمیم‌ها (شمارش از `docs/DECISIONS.md`)
| مورد | تعداد | شناسه‌ها |
|---|---|---|
| D قطعی | 22 | D-01..D-22 |
| P تأییدشده | 6 | P-02, 03, 04, 05, 12, 13 |
| P پیشنهادی | 11 | P-01, 06, 07, 08, 09, 10, 11, 14, 15, 16, 17 |
| OQ باز | 24 | OQ-LEGAL, -PAY, -PRIVACY, -CONTENT, OQ-IDV, 01, 04, SMS, PSP, PUSH, RTC, HOST, STORE, AI, E2EE, CAL, BRAND, ORG, REG, MON, 06, 07, 09, PSP-UNIT |
| OQ حل‌شده | 4 | OQ-02, 03, 05, 08 |

- **OQ-09 باز است:** کد ارز `IRT` **تأییدنشده** است. D-19 فقط تومان صحیح و پسوند `_toman` را قطعی می‌کند. هیچ default/CHECK ارزی قطعی نیست و API فیلد `currency` منتشر نمی‌کند.
- **OQ-SMS باز است:** تحویل OTP ورود جدا از D-21 (که فقط اعلان را پوشش می‌دهد) است.
- P-17 همچنان پیشنهادی است.

## 4. جدول نتایج بررسی
دامنه: همهٔ `*.md` ریشه و `docs/` (اسکریپت `qc.py` با `python3 -I` و `grep`). خروجی‌ها در همین اجرا ثبت شد.

| بررسی | نتیجه | روش / شاهد |
|---|---|---|
| لینک‌های داخلی Markdown | PASS | regex روی ساختار لینک Markdown، بررسی وجود فایل؛ 0 لینک خراب |
| تعریف شناسه‌های D/P/OQ | PASS | همهٔ شناسه‌های استفاده‌شده در `DECISIONS.md` تعریف‌اند؛ 0 تعریف‌نشده |
| شمارش تصمیم‌ها با گزارش | PASS | شمارش اسکریپتی بخش‌های DECISIONS؛ مطابق جدول بخش 3 |
| UUIDv7 | PASS | تنها در `CHANGELOG.md`, `CLAUDE.md`, `NEXT.md`, `docs/DECISIONS.md` و فقط به‌صورت نفی/تاریخچه؛ در DATABASE/API/SRS/ARCHITECTURE نیست |
| ناسازگاری `IRT`/OQ-09 | PASS | `grep -rn "IRT\|currency"`؛ `IRT` همه‌جا «پیشنهادی و تأییدنشده»؛ CHECK/default قطعی حذف شد |
| واحد پول (`*_amount` بدون `_toman`) | PASS | grep روی DATABASE و API؛ 0 مورد |
| بازار پروژه‌ها بدون جدول/API در MVP | PASS | `docs/DATABASE.md` §19 و `docs/API.md` §9.9 با 🔜 پس از MVP (D-20) |
| Push/SMS اعلان در MVP | PASS | grep کلیدواژه‌ها؛ باقی‌ماندهٔ DATABASE فقط در بخش‌های 🔜 است (بازبینی دستی) |
| وابستگی فازهای 05/06 | PASS | `docs/ROADMAP.md`: فقط 06→05؛ بازبینی دستی |
| اسکن الگوی راز | PASS | grep الگوهای `AKIA`, `-----BEGIN`, `sk-`, `ghp_` روی `*.md`؛ 0 مورد (این اسکن جایگزین `gitleaks` نیست) |
| فایل اجرایی/کد در مخزن | PASS | `find` فایل‌های غیر `.md`؛ 0 مورد |
| سازگاری معنایی D-18..D-22 بین اسناد | PASS (بازبینی دستی/متنی) | درستی فنی و حقوقی بازبینی نشده است |
| تست محصولی | NOT RUN | کدی وجود ندارد |
| PostgreSQL / مهاجرت | NOT RUN | اجرا نشده |
| CI (GitHub Actions، gitleaks، pip-audit) | NOT RUN | هنوز ساخته نشده |
| بازبینی حقوقی | NOT RUN | OQ-LEGAL* باز است |

FAIL: ندارد.

## 5. موارد عمداً باز
OQ-09، OQ-SMS و سایر OQ بخش 3؛ P پیشنهادی بخش 3؛ نسخه‌های دقیق Python/Django/PostgreSQL/Redis در Phase 01 تعیین می‌شود.

## 6. مرحلهٔ بعد
Phase 01 در `NEXT.md` آماده است و **شروع نشده**؛ PR **Merge نشده**. فقط با دستور صریح و جدید مالک.
