# گزارش M2.7 — اسکلت Flutter (پیش‌نویس؛ اعتبارسنجی‌نشده)

> **وضعیت:** کد نوشته شد ولی **هیچ‌کدام از `flutter pub get / gen-l10n / analyze / test` اجرا نشد.** دلیل: در محیط عامل Flutter/Dart نصب نیست و `pub.dev` و `storage.googleapis.com` با HTTP 403 مسدودند. بنابراین `pubspec.lock` تولید نشده، نسخه‌ها از منبع رسمی تأیید/پین نشده‌اند و معیار پایان («analyze/test سبز») **برآورده نشده است**. P-32 در 2026-12-19 تأیید شد و workflow اختصاصی در PR مستقل در حال آماده‌سازی است؛ تا اجرای موفق Flutter CI و ثبت شواهد، این PR نباید آمادهٔ ادغام تلقی شود.

## ۱. دامنهٔ نوشته‌شده
- `mobile/` طبق P-12: `lib/{app,core,features,l10n}`؛ Riverpod 3.x بدون codegen (P-01)؛ fa پیش‌فرض + en با ARB/`gen_l10n` (P-16)؛ RTL خودکار با Locale؛ تم موقت.
- ورود OTP با `FakeAuthRepository` (کد `000000`؛ OQ-SMS باز)؛ `HttpAuthRepository` روی قرارداد موجود؛ `ProfileRepository` روی `GET/PATCH /me`؛ refresh rotation تک‌پروازی در `HttpApiClient`.
- HTTP با `dart:io` (بدون وابستگی؛ P-31 تأییدنشده)؛ ذخیرهٔ توکن فقط `InMemoryTokenStore` (**جایگزین Keychain/Keystore نیست**؛ P-30 تأییدنشده).
- تست‌ها: `api_client_test`، `locale_test`، `login_widget_test` (RTL/LTR، OTP ساختگی، پیام ARB از `error.code`)، `golden_login_test` (skip تا تولید baseline).

## ۲. PERF
| مورد | وضعیت |
|---|---|
| 01 | کد نوشته شد (AsyncValue + skeleton)؛ اجرا نشده |
| 03 | dedupe GET؛ کلید = توکن دسترسی فعلی + زبان + مسیر/query (جداسازی نشست)؛ تست نوشته شد، اجرا نشده |
| 09 | فقط وابستگی‌های مصوب (flutter, flutter_localizations, flutter_riverpod, intl)؛ lock موجود نیست |
| 13 | timeout 15s؛ retry یک‌باره فقط GET؛ POST/PATCH بدون retry؛ تست نوشته شد |
| 16 | لغو واقعی: `CancelToken`→`AbortSignal`→`HttpClientRequest.abort()`؛ در GET مشترک فقط با لغو همهٔ مصرف‌کننده‌ها abort می‌شود؛ شمارندهٔ نسل در controller؛ تست نوشته شد، اجرا نشده. لغو POST/PATCH اثر سمت سرور را تضمین نمی‌کند |
| 21 | `ListView.builder` |
| 23 | `ref.watch(...select(...))` |
| 25 | **مشروط:** فونت سیستم؛ فایل فونت با مجوز روشن در دسترس نبود (بدون سرویس ثالث) |
| 27 | **طرح baseline (اجرا نشده):** پس از امکان اجرا: `flutter run --profile` روی دستگاه مرجع؛ ثبت cold-start (time-to-first-frame) و jank صفحهٔ ورود/پروفایل با DevTools؛ ۳ اجرا، میانه؛ ثبت در گزارش بدون هدف عددی تا تصمیم مالک |
PERF-10 (optimistic UI) برای مالی/رزرو ممنوع و استفاده نشده.

## ۳. موارد باز
- اجرای واقعی analyze/test، تولید `pubspec.lock`، تولید golden baseline.
- تصمیم مالک: P-30 و P-31 همچنان باز؛ P-32 در 2026-12-19 برای CI اختصاصی Flutter تأیید شد. دسترسی شبکهٔ runnerهای GitHub به pub.dev و Flutter SDK باید در اجرای workflow اثبات شود. اجرای نخست Run `50465787158` نشان داد checkout کم‌عمق SDK باعث شناسایی نسخه به‌صورت `0.0.0-unknown` و شکست حل `flutter_test` شد؛ workflow اصلاح شد تا checkout SDK با `fetch-depth: 0` تگ‌ها/تاریخچهٔ لازم را دریافت کند. نتیجهٔ اجرای اصلاح‌شده هنوز در انتظار است.
- ذخیرهٔ پایدار انتخاب زبان؛ `PATCH /me` locale؛ OQ-CAL/BRAND/SMS باز.

## ۴. محدودیت‌ها و اصلاحات پس از بازبینی (2026-12-18)
1. **اعتبارسنجی:** `flutter pub get/gen-l10n/analyze/test` اجرا نشده؛ CI قبلی فقط Backend/مستندات را پوشش می‌داد و جای Flutter را نمی‌گرفت. P-32 در 2026-12-19 تأیید شد؛ workflow اختصاصی Flutter در PR مستقل قرار گرفته و نتیجهٔ آن تا اجرای GitHub Actions هنوز موجود نیست. **راه اجرای محلی (برای مالک/توسعه‌دهنده):** `cd mobile && flutter pub get && flutter gen-l10n && flutter analyze && flutter test`؛ سپس `flutter test --update-goldens --dart-define=RUN_GOLDEN=true test/golden_login_test.dart` و ثبت خروجی/نسخهٔ Flutter در این گزارش و کامیت `pubspec.lock` و golden. تا آن زمان هیچ نتیجه‌ای ادعا نمی‌شود.
2. **Fake OTP:** پیش‌فرض `USE_FAKE_OTP=false`؛ فقط با opt-in صریح توسعه فعال می‌شود (تست‌ها با override در provider).
3. **ذخیرهٔ توکن:** `InMemoryTokenStore` پایدار/امن نیست؛ P-30 تأییدنشده؛ ورود واقعی و ادعای production-ready تا حل Keychain/Keystore مسدود است. توکن در log/UI نمی‌آید (`ApiException.toString` بدون message).
4. **locale (P-16):** انتخاب کاربر فقط در حافظه است؛ ذخیره/خواندن پایدار نیازمند ذخیره‌ساز (بستهٔ تأییدنشده یا P-30) و **محدودیت شناخته‌شدهٔ M2.7** است؛ همچنین `PATCH /me` برای `locale` فراخوانی نمی‌شود.
5. **وابستگی‌ها:** `intl: any` (مطابق الگوی `flutter_localizations`) و constraintها بدون lockfile؛ حل نسخه از منبع رسمی ممکن نشد (pub.dev مسدود). `flutter_lints ^6.0.0`/`flutter_riverpod ^3.0.0` تأییدنشده‌اند.
6. تا اجرای Flutter، هیچ‌یک از PERF-xx بالا «انجام‌شده با شواهد» نیست؛ وضعیت همه «کد نوشته شد، اجرا نشده» است.
7. **timeout و نتیجهٔ نامعلوم:** هر تلاش deadline متصل به `AbortSignal` دارد؛ با timeout انتقال واقعاً abort می‌شود (پیش از retry GET). برای POST/PATCH، timeout/قطع شدن یعنی **نتیجهٔ سمت سرور نامعلوم** (`ApiException.outcomeUnknown=true`)؛ شکست قطعی فرض نمی‌شود و retry خودکار ندارد (تکرار امن فقط با Idempotency-Key در مراحل مالی/رزرو). abort سمت کلاینت اثر سرور را تضمین‌شده لغو نمی‌کند. تست‌ها نوشته شد، اجرا نشده. listenerهای `CancelToken` پس از settle حذف می‌شوند.
