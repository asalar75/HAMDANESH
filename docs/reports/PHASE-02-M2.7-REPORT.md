# گزارش M2.7 — اسکلت Flutter (پیش‌نویس؛ اعتبارسنجی‌نشده)

> **وضعیت:** کد نوشته شد ولی **هیچ‌کدام از `flutter pub get / gen-l10n / analyze / test` اجرا نشد.** دلیل: در محیط عامل Flutter/Dart نصب نیست و `pub.dev` و `storage.googleapis.com` با HTTP 403 مسدودند. بنابراین `pubspec.lock` تولید نشده، نسخه‌ها از منبع رسمی تأیید/پین نشده‌اند و معیار پایان («analyze/test سبز») **برآورده نشده است**. تا اجرای واقعی (CI تأییدشده P-32 یا اجرای مالک) این PR نباید آمادهٔ ادغام تلقی شود.

## ۱. دامنهٔ نوشته‌شده
- `mobile/` طبق P-12: `lib/{app,core,features,l10n}`؛ Riverpod 3.x بدون codegen (P-01)؛ fa پیش‌فرض + en با ARB/`gen_l10n` (P-16)؛ RTL خودکار با Locale؛ تم موقت.
- ورود OTP با `FakeAuthRepository` (کد `000000`؛ OQ-SMS باز)؛ `HttpAuthRepository` روی قرارداد موجود؛ `ProfileRepository` روی `GET/PATCH /me`؛ refresh rotation تک‌پروازی در `HttpApiClient`.
- HTTP با `dart:io` (بدون وابستگی؛ P-31 تأییدنشده)؛ ذخیرهٔ توکن فقط `InMemoryTokenStore` (**جایگزین Keychain/Keystore نیست**؛ P-30 تأییدنشده).
- تست‌ها: `api_client_test`، `locale_test`، `login_widget_test` (RTL/LTR، OTP ساختگی، پیام ARB از `error.code`)، `golden_login_test` (skip تا تولید baseline).

## ۲. PERF
| مورد | وضعیت |
|---|---|
| 01 | کد نوشته شد (AsyncValue + skeleton)؛ اجرا نشده |
| 03 | dedupe GET در `HttpApiClient`؛ تست نوشته شد، اجرا نشده |
| 09 | فقط وابستگی‌های مصوب (flutter, flutter_localizations, flutter_riverpod, intl)؛ lock موجود نیست |
| 13 | timeout 15s؛ retry یک‌باره فقط GET؛ POST/PATCH بدون retry؛ تست نوشته شد |
| 16 | CancelToken + شمارندهٔ نسل در controller |
| 21 | `ListView.builder` |
| 23 | `ref.watch(...select(...))` |
| 25 | **مشروط:** فونت سیستم؛ فایل فونت با مجوز روشن در دسترس نبود (بدون سرویس ثالث) |
| 27 | **طرح baseline (اجرا نشده):** پس از امکان اجرا: `flutter run --profile` روی دستگاه مرجع؛ ثبت cold-start (time-to-first-frame) و jank صفحهٔ ورود/پروفایل با DevTools؛ ۳ اجرا، میانه؛ ثبت در گزارش بدون هدف عددی تا تصمیم مالک |
PERF-10 (optimistic UI) برای مالی/رزرو ممنوع و استفاده نشده.

## ۳. موارد باز
- اجرای واقعی analyze/test، تولید `pubspec.lock`، تولید golden baseline.
- تصمیم مالک: P-30، P-31، P-32؛ دسترسی شبکه (pub.dev / storage.googleapis.com).
- ذخیرهٔ پایدار انتخاب زبان؛ `PATCH /me` locale؛ OQ-CAL/BRAND/SMS باز.
