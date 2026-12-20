# CHANGELOG

قالب بر پایهٔ [Keep a Changelog](https://keepachangelog.com/) است. تاریخ‌ها به‌صورت UTC/میلادی ثبت می‌شوند.

## [Unreleased]
- M2.7 native CI hardening (PR #24): Android build retry now only on a log-proven HTTP 429; Gradle wrapper pins the official `distributionSha256Sum` for 8.14-all (checksum validated by the wrapper in CI); iOS Info.plist declares fa/en.
- M2.7 native (PR #24): genuine Flutter 3.38.5 `android/` + `ios/` projects (`ir.hamdanesh.app`, minSdk 24, compileSdk 37), Android backup/data-extraction rules, INTERNET permission, iOS Keychain `first_unlock_this_device` and generated Swift Package Manager plugin wiring, authentic `pubspec.lock`; CI enables SPM before pub get, tests Xcode package references, builds Android debug/release and inspects release manifest with aapt2. Code/native last validated on `94b9c4c31b2c4b3c1df91991342e0c76b88a61b3` (historical evidence: Flutter native push `50581226411` / pull_request `50581231094`, backend push `50581226423` / pull_request `50581231067`); latest docs-only HEAD at the time of this sync `c817f06b0247136c4126a7bf9c0a5979d0d24873` with all four CI runs green (Flutter native push `50594868740` / pull_request `50594873009`, 2/2 jobs each; backend push `50594868721` / pull_request `50594872998`, 5/5 jobs each); earlier `afe428a` and `c00d57b` results are historical): 41 tests passed + one documented golden skip, analyze clean; push/PR Flutter and backend CI green. iOS build and device tests NOT RUN.
- P-30: hardened secure-token cleanup so access/refresh deletions are attempted independently; native cleanup failure is surfaced without leaking platform errors, and startup fails closed if cleanup cannot be confirmed. Added tests for both deletion-failure paths and startup fail-closed behavior.
- Flutter CI (PR #22) validated the P-30 implementation: Flutter 3.38.5 / Dart 3.10.4, analyze clean, 33 tests passed and one golden test skipped (historical snapshot before native scaffold). — M2.7 (پیش‌نویس)
- افزودن اسکلت `mobile/` (Flutter، Riverpod، fa/en ARB، OTP ساختگی، `/me`) با CI اختصاصی Flutter (P-32): analyze بدون مشکل، ۳۱ تست موفق + ۱ golden skip.
- P-30 (Approved مشروط): `SecureTokenStore` روی `flutter_secure_storage 11.2.0` (pin دقیق) پشت `TokenStore`. **یادداشت تاریخی 2026-12-19:** در آن snapshot پروژهٔ native/lockfile هنوز نبود؛ PR #24 آن‌ها را اضافه کرد. وضعیت جاری: Android debug/release CI سبز؛ تست دستگاه و iOS build NOT RUN؛ production همچنان مسدود. P-31 باز. جزئیات: `docs/reports/PHASE-02-M2.7-REPORT.md`.

## [Unreleased]

### Added — Phase 01 [وضعیت در تاریخ 2026-11-20 / تاریخی؛ «در حال انجام» و «NOT RUN» آن زمان بعداً با شواهد CI تکمیل شد، به بخش‌های 2026-12-12 و 2026-12-13 بالاتر/پایین‌تر و `docs/reports/PHASE-01-REPORT.md` نگاه کنید] — 2026-11-20
- `backend/`: اسکلت Django 5.2 LTS (`config/settings/{base,dev,test,prod}`)، `apps/common` (مدل پایه UUIDv4، `IdempotencyKey`، `OutboxEvent`، سرویس‌های idempotency/outbox، middleware `X-Request-ID`، قالب خطا، صفحه‌بندی cursor، `health/live|ready`، OpenAPI با drf-spectacular، فیلد مبلغ `TomanField`/`TomanAmountField` با قاعدهٔ `_toman`)، Celery (worker/beat، تسک outbox)، migrationهای `0001_extensions` و `0002`.
- `deploy/docker/Dockerfile.backend`، `deploy/compose/compose.dev.yml`، `.env.example`، `.gitignore`، `.pre-commit-config.yaml`، `.github/workflows/ci.yml` (lint، mypy، import-linter، تست با PostgreSQL/Redis، pip-audit، gitleaks `--redact`، build Docker).
- تست‌ها: unit (22، اجرا و PASS)، integration/API (نوشته شده؛ NOT RUN).
- `docs/DECISIONS.md` §1.2 (V-01..V-04 نسخه‌ها؛ V-04 در آن زمان PENDING؛ بخشی در 2026-12-12 حل شد، پایین را ببینید)، `docs/qa/PHASE-01-ENV-CHECKLIST.md`، `docs/reports/PHASE-01-REPORT.md`؛ به‌روزرسانی README، API، DATABASE، TESTING، DEPLOYMENT.

### Added — docs: گزارش تصمیم‌یار، NFR و دستور اجرایی M2.7 (Flutter؛ شاخهٔ `hamdanesh-phase-02-m2.7-decision-brief`، Draft PR #19؛ Issue #18) — **وضعیت جاری: P-01/P-16 Approved (2026-12-16)؛ کدنویسی M2.7 فقط پس از ادغام PR #19 در `main` و دستور شروع صریح مالک**
- `docs/reports/PHASE-02-M2.7-DECISION-BRIEF.md` (مقایسهٔ P-01، قرارداد زبان P-16، شواهد با تاریخ، تصمیم‌های نیازمند مالک) و `docs/prompts/PHASE-02-M2.7-EXECUTION.md` (**تاریخی — در زمان ایجاد اولیه، 2026-12-16 صبح/ظهر:** گزارش پیشنهادی بود، prompt تا تأیید صریح مالک مسدود بود و P-01/P-16 هنوز Approved نشده بودند. **این وضعیت منسوخ است:** مالک P-01/P-16 را در 2026-12-16T16:31:38Z تأیید کرد و prompt به‌روز شد؛ مدخل بعدی همین بخش را ببینید). فقط مستندات؛ هیچ کد/وابستگی/CI تغییر نکرد.
- `docs/architecture/PERFORMANCE-AND-UX-NFR.md`: ماتریس ۲۷ الزام کارایی/UX/مقیاس‌پذیری (دستور تکمیلی مالک در Issue #18) با تفکیک M2.7 از فازهای بعد، گزینه‌ها و ریسک‌ها؛ لینک از ARCHITECTURE §5، SRS و prompt M2.7. فقط مستندات؛ خود این سند تصمیمی را تأیید نمی‌کند (انتخاب نهایی گزینه‌ها جدا و با تأیید مالک).
- ثبت مصوبهٔ مالک (Issue #18، 2026-12-16T16:31:38Z): **P-01 Approved** (Riverpod 3.x، بدون codegen) و **P-16 Approved** (fa پیش‌فرض + en؛ ARB+gen_l10n؛ gettext/.po/LocaleMiddleware؛ تقدم locale؛ رقم‌ها locale-aware؛ شمسی خارج از دامنه) در `docs/DECISIONS.md`؛ همگام‌سازی گزارش تصمیم‌یار، prompt اجرایی M2.7 (مرجع گیت Issue #18؛ دیگر P-01/P-16 را مسدود نمی‌داند) و NEXT.md. فقط مستندات؛ OQ-CAL/OQ-BRAND/OQ-SMS و سایر موارد باز.
- بازبینی فنی ChatGPT روی PR #19 (2026-12-17): همگام‌سازی `ARCHITECTURE.md` §5 با P-01/P-16 (بدون jalali util؛ fa+en؛ Riverpod)، اصلاح SRS AC-07 (UTC در API؛ نمایش شمسی موکول به OQ-CAL)، رفع ابهام PERF-04 (فقط Phase 04)، و ثبت پیشنهاد **P-30** (و ARCHITECTURE §اصول ۵ + یادداشت توضیحی D-08: شمسی مشروط به OQ-CAL) (و همگام‌سازی NFR-I18N-01 در SRS: شمسی مشروط به OQ-CAL) (بستهٔ `flutter_secure_storage`؛ تأییدنشده). فقط مستندات.

### Added — Phase 02 گام ششم: M2.6 پروفایل و `/me` — **ادغام‌شده** با PR #17 (merge commit `cd72e34763891e6f82f2e5ddcc59867047b8f759`؛ post-merge Run `49711381479` ۵/۵؛ 2026-12-16)
- `GET/PATCH /api/v1/me` (فهرست بستهٔ فیلدها، رد mass assignment، بدون IDOR، audit `identity.profile.update` فقط با نام فیلد)؛ بدون migration؛ `DELETE /me` پیاده نشد (P-28). پیشنهادهای P-26..P-29 در DECISIONS §2 (تأییدنشده). جزئیات: `docs/reports/PHASE-02-M2.6-REPORT.md`.
- اصلاح مانع امنیتی بازبینی: سقف ۱۶KiB بدنهٔ `PATCH /me` اکنون با خواندن واقعی stream (حداکثر ۱۶KiB+۱ بایت) اعمال می‌شود، نه فقط `Content-Length`؛ تست‌های ASGI بدون/با Content-Length نادرست.
- تست‌های WSGI (مسیر تولید Gunicorn) برای بدنهٔ بدون/نادرست `Content-Length`: fail-closed؛ chunked/بدون Content-Length در WSGI پشتیبانی نمی‌شود و مستند شد؛ همگام‌سازی §7 گزارش M2.6 با SHA/CIهای واقعی.

### Added — docs: دستور اجرای M2.6 (پروفایل و `/me`) — `docs/prompts/PHASE-02-EXECUTION-M2.6.md` (فقط مستندات؛ بدون کد؛ Issue #13)

### Added — Phase 02 گام پنجم: M2.5 audit پایه (PR #11، squash ادغام‌شده در `main`، 2026-12-15)
- `apps/audit`: `audit_events` (پارتیشن ماهانه + default، trigger ضد تغییر)، `audit_security_events`، `audit_blocklist` (فقط هش)؛ پورت `apps.common.contracts.audit`؛ redaction؛ سیم‌کشی رویدادهای RBAC/Identity؛ مجوز `audit.security_event.resolve` بدون اعطا به هیچ نقش؛ ۳ قرارداد import-linter. بدون endpoint/viewer. جزئیات: `docs/reports/PHASE-02-M2.5-REPORT.md`.

### Added — Phase 02 گام سوم: M2.4 RBAC (شاخهٔ `hamdanesh-phase-02-m2.4`، PR #8 باز؛ COMPLETE نیست)
- `apps/rbac`: جدول‌های `rbac_roles`/`rbac_permissions`/`rbac_role_permissions`/`rbac_user_roles` (migration `rbac.0001`)، seed idempotent/اتمیک (`seed_rbac`)، سرویس `access` (has/require permission، assign/revoke، انتساب سیستمی)، `require_permission` برای DRF، `user.roles` واقعی در `otp/verify`، ۳ قرارداد import-linter جدید. طبق دستور ناظر (P-23..P-25 مصوب): `client` پیش‌فرض در login (اتمیک/idempotent/بدون اعطای مجدد پس از revoke)، `rbac.role.*` فقط برای `super_admin`، کنترل دونفرهٔ نقش‌های ممتاز (`rbac_role_change_requests`، migrationهای `rbac.0002`/`0003`؛ وضعیت `expired` پس از بازبینی)؛ بدون API مدیریت نقش و بدون bootstrap ادمین. جزئیات: `docs/reports/PHASE-02-M2.4-REPORT.md`.

### Changed — M2.3 طبق کامنت مالک روی PR #6 (2026-12-13)
- عمر مطلق نشست ۳۰ روز قطعی شد (M2.3-D1)؛ `deactivated` مثل suspended/banned برای ورود OTP، refresh و Access JWT رد می‌شود و نشست revoke می‌شود (M2.3-D2)؛ exp توکن دسترسی به سقف نشست محدود شد؛ تست‌ها اضافه/اصلاح شد. P-01/P-15/P-16 و OQها باز می‌مانند.

### Added — Phase 02 گام دوم: M2.3 نشست و توکن (شاخهٔ `hamdanesh-phase-02-m2.3`، PR باز؛ COMPLETE نیست)
- `identity_sessions` و `identity_refresh_token_history` (افزودهٔ M2.3)؛ access JWT (HS256 allowlist، `kid`، کلید جدا از `SECRET_KEY`)، refresh opaque با فقط hash، rotation اتمیک با قفل ردیف و تشخیص replay هر نسل؛ `POST /auth/otp/verify`، `/auth/token/refresh`، `/auth/logout`، `GET /auth/sessions`، `DELETE /auth/sessions/{id}`؛ وابستگی جدید PyJWT. env جدید production: `JWT_SIGNING_KEY`. جزئیات: `docs/reports/PHASE-02-M2.3-REPORT.md`.

### Added — Phase 02 گام اول: M2.1/M2.2 (ادغام‌شده در PR #5؛ شاخهٔ `hamdanesh-phase-02`؛ COMPLETE نیست)
- `apps/identity` (جدول‌های `identity_users` و `identity_otp_challenges`)، سرویس OTP (HMAC، مصرف یک‌بار، سقف تلاش، قفل ردیف)، rate limit Redis، Adapter تحویل Fake (dev/test؛ در production فقط `disabled`)، `POST /api/v1/auth/otp/request`. بدون session/refresh (گیت P-06)، بدون SMS واقعی (OQ-SMS). جزئیات: `docs/reports/PHASE-02-REPORT.md`.

### Status — Phase 01 MERGED into main (2026-12-13)
- PR #2 با روش Squash ادغام شد (2026-12-13T07:52:29Z)؛ commit ادغام `a1a89805f3e0ca2892805ac9d5fce9f888bf55c5`؛ CI push روی آن Run 49084063697 `success` (مربوط به commit ادغام؛ مبنای اعتبارسنجی کد همچنان Run 48946174733 روی `92d1552`). شاخهٔ `hamdanesh-phase-01` برای سابقه نگه داشته شد. Phase 02 هنوز شروع نشده و نیازمند دستور صریح مالک؛ P-17 و OQها باز.

### Status — Phase 01 COMPLETE (2026-12-13) [تاریخی: وضعیت همان زمان، پیش از ادغام؛ وضعیت جاری ادغام در بخش «MERGED into main» بالاتر است]
- Phase 01 با تأیید صریح مالک COMPLETE اعلام شد (شاخهٔ `hamdanesh-phase-01`؛ فقط پایهٔ Backend). مبنای اعتبارسنجی کد: `92d1552` / CI Run 48946174733؛ کامیت‌های بعدی فقط مستندات‌اند. [تاریخی: در آن زمان ادغام نشده بود؛ بعداً ادغام شد] P-17 و OQها باز؛ Phase 02 شروع نشده.

### Changed — Phase 01 (اجرای مصوبات P-18..P-22، 2026-12-12)
- Outbox: سقف `OUTBOX_MAX_ATTEMPTS` شامل crash worker (رخداد سمی ⇒ `failed` اتمیک، بدون حذف)؛ 5 تست واقعی جدید.
- Compose/CI: حذف MinIO (P-19)؛ Redis `8.2.13-alpine` (P-20)؛ `actions/checkout` v7.0.1 و `setup-python` v7.1.0 با SHA کامل، gitleaks 8.30.1 با sha256 (P-21)؛ uv 0.11.32 pinشده + `requirements/compile.sh` (P-22).
- حذف تنظیم بلااستفادهٔ `S3_ENDPOINT` و متغیرهای MinIO از `.env.example`.

### Added/Fixed — Phase 01 (تکمیل اعتبارسنجی محیط، 2026-12-12)
- تست‌های بازیابی Outbox با worker واقعی (SIGKILL، lease، reclaim، worker قدیمی)؛ lockfileهای hash‌دار `backend/requirements/{prod,dev}.lock`؛ CI و Dockerfile از lock نصب می‌کنند؛ job `compose-smoke` و `deploy/scripts/compose-smoke.sh`؛ مرحلهٔ rollback مهاجرت در CI.
- رفع: `celery beat` در Compose به‌خاطر `PermissionError` روی `/app` بالا نمی‌آمد (schedule به `/tmp`)؛ خطاهای mypy 2.4 در تست جدید.
- یافته‌های باز (نیازمند تصمیم مالک): P-18..P-22 در `docs/DECISIONS.md`.

### Fixed — Phase 01 — 2026-12-11
- تست `test_request_that_lost_its_lease_*` (اتصال مستقل برای شبیه‌سازی take-over)؛ علت شکست CI Run 44804333366 خطای طراحی تست بود نه سرویس. جزئیات: `docs/reports/PHASE-01-REPORT.md` §0.

- **[وضعیت تاریخی 2026-11-20؛ وضعیت فعلی در بخش‌های «Changed/Added/Fixed» 2026-12-12 بالا و در گزارش]** Phase 01 تکمیل‌شده نبود: Docker، PostgreSQL، Redis، migration، CI و تست‌های integration اجرا نشده‌اند.

### Added — Phase 00 (2026-11-19)
- مستندات پایه: `README.md`, `CLAUDE.md`, `CHANGELOG.md`, `NEXT.md`
- `docs/SRS.md`, `docs/ARCHITECTURE.md`, `docs/DATABASE.md`, `docs/API.md`, `docs/SECURITY.md`
- `docs/ROADMAP.md`, `docs/DECISIONS.md`, `docs/TESTING.md`, `docs/DEPLOYMENT.md`
- `docs/reports/PHASE-00-REPORT.md` (گزارش نهایی Phase 00)

### Changed
- `README.md` از یک عنوان تک‌خطی به README کامل پروژه گسترش یافت (عنوان اصلی حفظ شد).

### Changed — اصلاح مستندات Phase 00 طبق تصمیم‌های جدید مالک (2026-11-19)
- `docs/DECISIONS.md`: ثبت **D-18** (محدودهٔ MVP)، **D-19** (واحد پول: تومان)، **D-20** (بازار پروژه‌ها در MVP فعال نمی‌شود)؛ OQ-02، OQ-03 و OQ-05 حل‌شده علامت خورد (حذف نشد)؛ افزودن P-17 (مرز فاز 05/06) و OQ-06 تا OQ-09 و OQ-PSP-UNIT.
- `docs/SRS.md` (0.2): بخش 1.1 محدودهٔ MVP؛ اولویت‌ها (M/S) با D-18 هماهنگ شد؛ FR-PAY-10، FR-ADM-06، NFR-MONEY-01، AC-11، AC-12.
- `docs/ROADMAP.md` (0.2): تفکیک فازهای MVP/پس از MVP؛ جدول مرز مسئولیت فازهای 05 و 06؛ Phase 05 و 06 بازنویسی؛ Phase 11 به بخش MVP و پس‌ازMVP تقسیم شد؛ وابستگی دوری برطرف شد (جهت 06 → 05).
- `docs/ARCHITECTURE.md` (0.2): ستون فاز برای ماژول‌ها؛ `booking`/`consultations` فقط به `common/contracts` وابسته‌اند؛ §7.5 قاعدهٔ تومان؛ §11 قرارداد پرداخت.
- `docs/DATABASE.md` (0.2): واحد پول تومان (`currency` = `IRT` — *وضعیت در زمان ثبت؛ بعداً با ورودی «اصلاح یافته‌های بازبینی» زیر جایگزین شد: IRT تأییدنشده است*)؛ نقشهٔ MVP؛ علامت 🔜 برای ماژول‌های آینده؛ `order_id` بدون FK تا فاز 06.
- `docs/API.md` (0.2): مبالغ تومان؛ برچسب 🟢 MVP / 🔜 پس از MVP؛ endpointهای ادمین مشاوره.
- `docs/TESTING.md`: تست‌های واحد تبدیل درگاه و تست‌های قرارداد پرداخت.
- `NEXT.md`: محدودهٔ MVP، تصمیم‌های نیازمند تأیید برای Phase 01 (P-02، P-03، P-04، P-05، P-12، P-13)، مرز فازهای 05/06.
- هیچ قابلیت خارج از MVP حذف نشد؛ فقط اولویت و فاز آن‌ها اصلاح شد. هیچ P-xx تأیید نشد و فناوری‌ها بدون تغییر ماندند. *(وضعیت در زمان ثبت؛ بعداً با ورودی «FINAL PHASE 00» زیر اصلاح شد: P-02/03/04/05/12/13 تأیید شدند.)*

### Changed — FINAL PHASE 00: ثبت تصمیم‌های قطعی و آماده‌سازی Phase 01 (2026-11-19)
- `docs/DECISIONS.md`: ثبت نهایی **D-18 تا D-22**؛ D-19 با قاعدهٔ پسوند `_toman`؛ **D-21** (اعلان MVP فقط Inbox درون‌برنامه‌ای؛ Push/SMS پس از MVP)؛ **D-22** (UUIDv4؛ UUIDv7 از تصمیم‌های فعال حذف شد). P-02، P-03، P-04، P-05، P-12 و P-13 به بخش «تأییدشده» با شناسه، تاریخ و دلیل منتقل شد. OQ-08 حل‌شده علامت خورد.
- `docs/DATABASE.md` (0.3): کلیدها UUIDv4؛ همهٔ ستون‌های مبلغ با پسوند `_toman`؛ جدول `notifications_notifications` (`level`, `dedup_key`, `read_at`)؛ `notifications_preferences`/`notifications_deliveries`/`identity_devices.push_*` علامت 🔜.
- `docs/API.md` (0.3): فیلدهای `*_toman`؛ endpointهای Inbox درون‌برنامه‌ای (فهرست، unread-count، read، read-all)؛ endpointهای Push/دستگاه علامت 🔜.
- `docs/SRS.md` (0.3): FR-NTF-01/03/04/05 (Inbox)؛ AC-13 (اعلان) و AC-14 (UUIDv4).
- `docs/ARCHITECTURE.md` (0.3): §12 معماری اعلان‌ها (پورت `NotificationChannel`، رجیستری کانال‌ها)؛ ابزارهای تأییدشده.
- `docs/SECURITY.md` (0.2)، `docs/DEPLOYMENT.md` (0.2)، `docs/TESTING.md` (0.2)، `docs/ROADMAP.md` (0.3): هماهنگ‌سازی با تصمیم‌های بالا؛ CI حداقلی Phase 01؛ M5.6 به Inbox تغییر کرد و M5.10 (Push/SMS) پس از MVP افزوده شد.
- `CLAUDE.md`، `README.md`، `NEXT.md`: به‌روزرسانی؛ NEXT.md برای Phase 01 آماده شد (اجرا نشده؛ نیازمند دستور جدید مالک).
- `docs/reports/PHASE-00-REPORT.md`: بازنویسی بر اساس وضعیت واقعی.
- هیچ قابلیت خارج از MVP حذف نشد. OQ-SMS (تحویل OTP ورود) همچنان باز است.

### Changed — اصلاح یافته‌های بازبینی نهایی (2026-11-19)
- OQ-09 باز ماند: کد ارز `IRT` تأییدنشده است و D-19 فقط تومان صحیح و `_toman` را قطعی می‌کند. در `docs/DATABASE.md` قید `CHECK (currency='IRT')` و default قطعی حذف و به‌عنوان تصمیم معلق مستند شد؛ `docs/API.md` همچنان `currency` منتشر نمی‌کند. این ورودی هر اشارهٔ قدیمی به `IRT` به‌عنوان مقدار قطعی را جایگزین می‌کند.
- `docs/reports/PHASE-00-REPORT.md` مستقل و ممیزی‌پذیر بازنویسی شد (جدول PASS/FAIL/NOT RUN با روش بررسی).
- ورودی‌های قدیمی همین فایل با برچسب «وضعیت در زمان ثبت» علامت خوردند؛ تاریخچه حذف نشد.
- `docs/prompts/` فقط دستورهای مالک است، نه سند محصولی.

### Changed — پیگیری نهایی ممیزی (2026-11-19)
- ستون `currency`: فهرست دقیق ۱۸ جدول (۱۱ MVP + ۷ آینده)؛ ردیف‌ها در DATABASE «⏸ معلق OQ-09» شد؛ سه گزینه (A حذف موقت، B nullable، C توقف) با پیامد در `NEXT.md` §3.5 ثبت شد؛ هیچ‌کدام انتخاب نشد.
- `docs/qa/PHASE-00-QC.md`: روش بازتولید بررسی‌ها (اسکریپت به‌صورت متن، نه فایل اجرایی)؛ گزارش با تنزل موارد بدون شاهد به NOT VERIFIED بازنویسی شد.

### Changed — تصمیم مالک دربارهٔ ستون currency (D-23؛ 2026-11-19)
- **D-23 (Approved، گزینه A):** ستون `currency` از ۱۱ جدول MVP در `docs/DATABASE.md` حذف شد؛ UQهای `ledger_accounts` و `wallet_wallets` و ارجاع‌های inline (`payments_refunds`, `payments_invoices`) و توضیح ترازبندی دفترکل بدون `currency` شد. ۷ جدول آینده و OQ-09 (کد ارز، `IRT` تأییدنشده) بدون تغییر باز ماندند. D-19 بدون تغییر. `NEXT.md` §3.5 به «تصمیم گرفته‌شده» تغییر کرد (این ورودی ورودی قبلی «پیگیری نهایی ممیزی» دربارهٔ گزینه‌های A/B/C و برچسب «⏸ معلق» را برای ۱۱ جدول MVP جایگزین می‌کند).

### Notes
- هیچ کد اجرایی، دیتابیس واقعی یا سرویس خارجی در این مرحله ایجاد نشد.
