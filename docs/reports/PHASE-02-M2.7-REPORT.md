# گزارش M2.7 — اسکلت Flutter (Draft؛ CI Flutter سبز، موارد باز پابرجا)

> **خلاصهٔ وضعیت (2026-12-19):** P-32 (CI موبایل) **Approved** است و CI اختصاصی Flutter (PR #22) روی SHA `df72a6c0302b2a52d3df454a583586c9e6e2a216` اجرا و موفق شده است. **شواهد CI** در §۳ و **کارهای باز / موانع تکمیل** در §۴ جدا آمده‌اند. موارد باز حذف یا تأیید ضمنی نشده‌اند؛ هیچ PR بدون تأیید نهایی مالک ادغام نمی‌شود.

## ۱. دامنهٔ نوشته‌شده
- `mobile/` طبق P-12: `lib/{app,core,features,l10n}`؛ Riverpod 3.x بدون codegen (P-01)؛ fa پیش‌فرض + en با ARB/`gen_l10n` (P-16)؛ RTL خودکار با Locale؛ تم موقت.
- ورود OTP با `FakeAuthRepository` (کد `000000`؛ OQ-SMS باز)؛ `HttpAuthRepository` روی قرارداد موجود؛ `ProfileRepository` روی `GET/PATCH /me`؛ refresh rotation تک‌پروازی در `HttpApiClient`.
- HTTP با `dart:io` (بدون وابستگی؛ P-31 تأییدنشده)؛ ذخیرهٔ توکن فقط `InMemoryTokenStore` (**جایگزین Keychain/Keystore نیست**؛ P-30 تأییدنشده).
- تست‌ها: `api_client_test`، `locale_test`، `login_widget_test` (RTL/LTR، OTP ساختگی، پیام ARB از `error.code`)، `golden_login_test` (skip تا تولید baseline).


## ۲. PERF (کد + تست واحد؛ اجرا در CI، نه روی دستگاه)
| مورد | وضعیت |
|---|---|
| 01 | AsyncValue + skeleton؛ در widget test CI اجرا شد |
| 03 | dedupe GET؛ کلید = توکن دسترسی فعلی + زبان + مسیر/query؛ تست واحد در CI موفق |
| 09 | فقط وابستگی‌های مصوب (flutter, flutter_localizations, flutter_riverpod, intl) + dev: flutter_test, flutter_lints؛ `pubspec.lock` کامیت نشده |
| 13 | timeout 15s؛ retry یک‌باره فقط GET؛ POST/PATCH بدون retry؛ تست واحد در CI موفق |
| 16 | لغو واقعی `CancelToken`→`AbortSignal`→abort درخواست؛ GET مشترک فقط با لغو همهٔ مصرف‌کننده‌ها abort می‌شود؛ شمارندهٔ نسل در controller؛ تست واحد در CI موفق. لغو POST/PATCH اثر سمت سرور را تضمین نمی‌کند |
| 21 | `ListView.builder` |
| 23 | `ref.watch(...select(...))` |
| 25 | **مشروط:** فونت سیستم؛ فایل فونت با مجوز روشن در دسترس نبود (بدون سرویس ثالث) |
| 27 | **طرح baseline (اجرا نشده):** `flutter run --profile` روی دستگاه مرجع؛ ثبت cold-start و jank صفحهٔ ورود/پروفایل با DevTools؛ ۳ اجرا، میانه؛ بدون هدف عددی تا تصمیم مالک |
PERF-10 (optimistic UI) برای مالی/رزرو ممنوع و استفاده نشده.

## ۳. شواهد CI (واقعی)
- **SHA معتبر فعلی:** `df72a6c0302b2a52d3df454a583586c9e6e2a216` (شاخهٔ `ci/flutter-m2.7`، PR #22).
- flutter-ci push Run `50469121367` ✅ و pull_request Run `50469127675` ✅؛ Backend ci pull_request Run `50469127699` ✅.
- Flutter 3.38.5 / Dart 3.10.4؛ `pub get` ✅، `gen-l10n` ✅، `analyze`: «No issues found!»، `test`: «+20 ~1: All tests passed!» (۲۰ موفق، ۱ skip = golden).
- تاریخچهٔ تلاش‌ها (فقط تاریخی): `d3835db` → `pub get` شکست (SDK بدون tag)؛ اصلاح workflow؛ `b3a2d0d` → analyze با ۱۷ مورد (nullable `AppLocalizations`، `copyWithPrevious`، `BuildContext` پس از await) → رفع؛ `4c07567` → analyze سبز و ۲ تست شکست (زبان دستگاه CI انگلیسی؛ فرض تست اشتباه بود) → `deviceLanguageProvider` قابل override؛ `5d8f82a` → هر دو Flutter run موفق (Runهای `50468807767`/`50468813664`)؛ `df72a6c` فقط شامل ادغام مستندات است و دوباره سبز شد.
- شاخهٔ PR #20 (`hamdanesh-phase-02-m2.7`) workflow Flutter ندارد؛ کد/تست‌های آن داخل `df72a6c` اجرا شده‌اند.

## ۴. کارهای باز / موانع تکمیل (حذف یا تأیید ضمنی نشده)
1. `pubspec.lock` کامیت نشده (resolve در CI انجام می‌شود ولی lock پین نشده).
2. `intl: any` (مطابق الگوی `flutter_localizations`)؛ پین/تأیید نسخه باز است.
3. وضعیت تأیید `flutter_lints ^6.0.0` (و `flutter_riverpod ^3.0.0` فراتر از P-01) باز است.
4. golden baseline تولید نشده؛ تست golden skip است (`--update-goldens --dart-define=RUN_GOLDEN=true` و کامیت baseline لازم است).
5. **P-30:** ذخیرهٔ امن توکن (Keychain/Keystore) تأییدنشده؛ `InMemoryTokenStore` پایدار/امن نیست و ورود واقعی/ادعای production-ready تا حل آن مسدود است. توکن در log/UI نمی‌آید.
6. **P-31:** `dio` تأییدنشده؛ HTTP فعلی `dart:io` است.
7. **locale:** انتخاب کاربر فقط در حافظه است (ماندگاری نیازمند ذخیره‌ساز تأییدنشده)؛ `PATCH /me` برای `locale` فراخوانی نمی‌شود.
8. **PERF-27:** اندازه‌گیری روی دستگاه واقعی انجام نشده؛ تست integration/دستگاه نیست.
9. OQ-CAL / OQ-BRAND / OQ-SMS باز. Fake OTP فقط با `USE_FAKE_OTP=true` (پیش‌فرض false).
10. **timeout:** برای POST/PATCH، timeout یعنی نتیجهٔ سمت سرور نامعلوم (`ApiException.outcomeUnknown=true`) و retry خودکار ندارد؛ تکرار امن فقط با Idempotency-Key در مراحل مالی/رزرو؛ abort سمت کلاینت اثر سرور را لغو نمی‌کند.
