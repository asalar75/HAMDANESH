# گزارش M2.7 — اسکلت Flutter (پیش‌نویس؛ اعتبارسنجی‌نشده)

> **وضعیت (2026-12-19):** `flutter pub get / gen-l10n / analyze / test` در CI اختصاصی Flutter (P-32، PR #22، Flutter 3.38.5 / Dart 3.10.4) روی HEAD شاخهٔ `ci/flutter-m2.7` **با موفقیت اجرا شد** (جزئیات §۵). `pubspec.lock` هنوز نیست، golden baseline تولید نشده و P-30/P-31 تأییدنشده‌اند؛ پس ادغام بدون تأیید مالک و رفع این موارد ممنوع است.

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
- تصمیم مالک: P-30، P-31، P-32؛ دسترسی شبکه (pub.dev / storage.googleapis.com).
- ذخیرهٔ پایدار انتخاب زبان؛ `PATCH /me` locale؛ OQ-CAL/BRAND/SMS باز.

## ۴. محدودیت‌ها و اصلاحات پس از بازبینی (2026-12-18)
1. **اعتبارسنجی:** `flutter pub get/gen-l10n/analyze/test` اجرا نشده؛ CI فعلی (push `50298414381` / pull_request `50298421693` روی `d018788`، ۵/۵) فقط Backend/مستندات را پوشش می‌دهد و جای Flutter را نمی‌گیرد. P-32 تأییدنشده است. **راه اجرای محلی (برای مالک/توسعه‌دهنده):** `cd mobile && flutter pub get && flutter gen-l10n && flutter analyze && flutter test`؛ سپس `flutter test --update-goldens --dart-define=RUN_GOLDEN=true test/golden_login_test.dart` و ثبت خروجی/نسخهٔ Flutter در این گزارش و کامیت `pubspec.lock` و golden. تا آن زمان هیچ نتیجه‌ای ادعا نمی‌شود.
2. **Fake OTP:** پیش‌فرض `USE_FAKE_OTP=false`؛ فقط با opt-in صریح توسعه فعال می‌شود (تست‌ها با override در provider).
3. **ذخیرهٔ توکن:** `InMemoryTokenStore` پایدار/امن نیست؛ P-30 تأییدنشده؛ ورود واقعی و ادعای production-ready تا حل Keychain/Keystore مسدود است. توکن در log/UI نمی‌آید (`ApiException.toString` بدون message).
4. **locale (P-16):** انتخاب کاربر فقط در حافظه است؛ ذخیره/خواندن پایدار نیازمند ذخیره‌ساز (بستهٔ تأییدنشده یا P-30) و **محدودیت شناخته‌شدهٔ M2.7** است؛ همچنین `PATCH /me` برای `locale` فراخوانی نمی‌شود.
5. **وابستگی‌ها:** `intl: any` (مطابق الگوی `flutter_localizations`) و constraintها بدون lockfile؛ حل نسخه از منبع رسمی ممکن نشد (pub.dev مسدود). `flutter_lints ^6.0.0`/`flutter_riverpod ^3.0.0` تأییدنشده‌اند.
6. تا اجرای Flutter، هیچ‌یک از PERF-xx بالا «انجام‌شده با شواهد» نیست؛ وضعیت همه «کد نوشته شد، اجرا نشده» است.
7. **timeout و نتیجهٔ نامعلوم:** هر تلاش deadline متصل به `AbortSignal` دارد؛ با timeout انتقال واقعاً abort می‌شود (پیش از retry GET). برای POST/PATCH، timeout/قطع شدن یعنی **نتیجهٔ سمت سرور نامعلوم** (`ApiException.outcomeUnknown=true`)؛ شکست قطعی فرض نمی‌شود و retry خودکار ندارد (تکرار امن فقط با Idempotency-Key در مراحل مالی/رزرو). abort سمت کلاینت اثر سرور را تضمین‌شده لغو نمی‌کند. تست‌ها نوشته شد، اجرا نشده. listenerهای `CancelToken` پس از settle حذف می‌شوند.

## ۵. نتایج واقعی CI Flutter (P-32)
- اجرای اول (`d3835db`): `pub get` شکست (SDK بدون tag ⇒ `0.0.0-unknown`) ⇒ اصلاح workflow (`fetch-tags`) توسط PR #22.
- اجرای دوم (`b3a2d0d`): pub get و gen-l10n موفق؛ `flutter analyze` شکست با **۱۷ مورد** (nullable `AppLocalizations`، `copyWithPrevious` داخلی Riverpod، `BuildContext` پس از await). رفع: `nullable-getter: false` در `l10n.yaml`؛ حالت loading با `AsyncLoading<Profile>()` عمومی؛ `Navigator.of(context)` پیش از `await` + `context.mounted`.
- اجرای سوم (`4c07567`): analyze **بدون مشکل**؛ تست‌ها: ۱۶ موفق، ۱ skip (golden)، **۲ شکست** در `login_widget_test` — علت: زبان دستگاه ران‌کنندهٔ CI انگلیسی بود و (طبق P-16) اپ LTR/en شد؛ تست‌ها زبان دستگاه را ثابت فرض می‌کردند. رفع: `deviceLanguageProvider` قابل override + تست جدید «زبان دستگاه en ⇒ LTR».
- اجرای نهایی (`5d8f82a`): push Run `50468807767` و pull_request Run `50468813664`: **هر دو success**؛ `pub get`، `gen-l10n`، `analyze` («No issues found!») و `flutter test` («+20 ~1: All tests passed!» = ۲۰ موفق، ۱ skip golden).
- **هنوز باز:** `pubspec.lock` (resolve در CI انجام شد ولی lock کامیت نشده)، `intl: any`، golden baseline، تست‌های integration/دستگاه، P-30 (Keychain/Keystore)، P-31 (`dio`)، ماندگاری locale. PERF-xx اکنون «کد + تست واحد اجراشده در CI»‌اند؛ اندازه‌گیری PERF-27 (روی دستگاه) انجام نشده.
