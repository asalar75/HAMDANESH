# گزارش M2.7 — اسکلت Flutter (Draft؛ P-30 در کد پیاده‌شده، پذیرش production مسدود)

> **خلاصهٔ وضعیت (2026-12-20):** P-32 (CI موبایل) **Approved** و P-30 (`flutter_secure_storage` 11.2.0) **Approved مشروط** و در کد پیاده شده است (§۳‑ب)؛ CI کامل (analyze + ۳۳ تست موفق + ۱ golden skip) روی HEAD فعلی شاخهٔ CI در PR #22 سبز است. **ولی** پذیرش نهایی و ورود production مسدود است: پروژهٔ native (`mobile/android`, `mobile/ios`) وجود ندارد، هیچ تست Android/iOS اجرا نشده و `pubspec.lock` کامیت نشده. P-31 **باز و تأییدنشده** است. شواهد CI در §۳/§۳‑ب و کارهای باز در §۴. هیچ PR بدون تأیید نهایی مالک ادغام نمی‌شود.

## ۱. دامنهٔ نوشته‌شده
- `mobile/` طبق P-12: `lib/{app,core,features,l10n}`؛ Riverpod 3.x بدون codegen (P-01)؛ fa پیش‌فرض + en با ARB/`gen_l10n` (P-16)؛ RTL خودکار با Locale؛ تم موقت.
- ورود OTP با `FakeAuthRepository` (کد `000000`؛ OQ-SMS باز)؛ `HttpAuthRepository` روی قرارداد موجود؛ `ProfileRepository` روی `GET/PATCH /me`؛ refresh rotation تک‌پروازی در `HttpApiClient`.
- HTTP با `dart:io` (بدون وابستگی؛ P-31 باز و تأییدنشده)؛ ذخیرهٔ توکن: `SecureTokenStore` روی `flutter_secure_storage 11.2.0` (P-30 Approved مشروط؛ §۳‑ب) پشت `TokenStore`؛ `InMemoryTokenStore` فقط تست/پیش‌فرض Provider و غیر production. **تا وجود پروژهٔ native و تست دستگاه، ذخیرهٔ امن در عمل آزمایش نشده است.**
- تست‌ها: `api_client_test`، `locale_test`، `login_widget_test` (RTL/LTR، OTP ساختگی، پیام ARB از `error.code`)، `golden_login_test` (skip تا تولید baseline).


## ۲. PERF (کد + تست واحد؛ اجرا در CI، نه روی دستگاه)
| مورد | وضعیت |
|---|---|
| 01 | AsyncValue + skeleton؛ در widget test CI اجرا شد |
| 03 | dedupe GET؛ کلید = توکن دسترسی فعلی + زبان + مسیر/query؛ تست واحد در CI موفق |
| 09 | دسته‌بندی وابستگی‌ها: `flutter`/`flutter_localizations`/`flutter_test` از SDK؛ `flutter_riverpod ^3.0.0` طبق P-01 (Approved؛ constraint دقیق بدون lock پین نشده)؛ `intl: any` بدون pin و وضعیت نسخه **باز**؛ `flutter_lints ^6.0.0` **تأیید مستقل ندارد** (Approved تلقی نمی‌شود)؛ `pubspec.lock` کامیت نشده. P-32 فقط CI را تأیید می‌کند، نه هیچ بسته‌ای |
| 13 | timeout 15s؛ retry یک‌باره فقط GET؛ POST/PATCH بدون retry؛ تست واحد در CI موفق |
| 16 | لغو واقعی `CancelToken`→`AbortSignal`→abort درخواست؛ GET مشترک فقط با لغو همهٔ مصرف‌کننده‌ها abort می‌شود؛ شمارندهٔ نسل در controller؛ تست واحد در CI موفق. لغو POST/PATCH اثر سمت سرور را تضمین نمی‌کند |
| 21 | `ListView.builder` |
| 23 | `ref.watch(...select(...))` |
| 25 | **مشروط:** فونت سیستم؛ فایل فونت با مجوز روشن در دسترس نبود (بدون سرویس ثالث) |
| 27 | **طرح baseline (اجرا نشده):** `flutter run --profile` روی دستگاه مرجع؛ ثبت cold-start و jank صفحهٔ ورود/پروفایل با DevTools؛ ۳ اجرا، میانه؛ بدون هدف عددی تا تصمیم مالک |
PERF-10 (optimistic UI) برای مالی/رزرو ممنوع و استفاده نشده.

## ۳. شواهد CI (واقعی)
**مرزبندی:** workflow Flutter (P-32) در PR #22 است و شاخهٔ آن (`ci/flutter-m2.7`) روی base = شاخهٔ PR #20 ساخته شده؛ بنابراین Runهای Flutter **مستقیماً متعلق به SHA شاخهٔ PR #20 نیستند**؛ آن‌ها همان کد `mobile/` را اجرا می‌کنند (ادغام شاخهٔ M2.7 در شاخهٔ CI). روی شاخهٔ PR #20 فقط CI عمومی (Backend) اجرا می‌شود.

**آخرین شواهد موفق (HEADهای دقیق، 2026-12-20):**
- PR #20 HEAD `a0039c48c4c596e5fb8fbbe17373ab339645b064`: CI عمومی push Run `50542051744` ✅ و pull_request Run `50542050592` ✅؛ هر دو ۵/۵ job.
- PR #22 HEAD `539b6000b8c64261033257ab09432484e47d7057` (merge commit شامل آخرین کد/تست‌های P-30 از PR #20؛ workflow حفظ شده): Flutter push Run `50542116763` ✅ و pull_request Run `50542120677` ✅؛ هر دو ۱/۱. Backend pull_request Run `50542120621` در زمان نگارش در حال اجرا بود.
- Flutter 3.38.5 / Dart 3.10.4؛ `pub get`، `gen-l10n`، `analyze` («No issues found!») و `test` («+33 ~1: All tests passed!») موفق. Golden test تنها skip است.
- **مرزبندی حفظ شده:** Flutter CI در PR #22 اجرا می‌شود، نه مستقیماً روی SHA شاخهٔ PR #20؛ PR #22 base دقیقاً HEAD فعلی PR #20 است و compare نشان می‌دهد صفر commit عقب است.
- CI جدید PR #20 روی SHA همین سند پس از commit دوباره اجرا می‌شود؛ شواهد نهایی آن در کامنت بعدی ثبت می‌شود.

**سابقه (فقط تاریخی، نه شاهد فعلی):** `df72a6c0302b2a52d3df454a583586c9e6e2a216` با Runهای Flutter `50469121367`/`50469127675` و Backend `50469127699`. تلاش‌های قبلی: `d3835db` → `pub get` شکست (SDK بدون tag)؛ `b3a2d0d` → analyze با ۱۷ مورد؛ `4c07567` → analyze سبز و ۲ تست شکست (زبان دستگاه CI انگلیسی؛ فرض تست اشتباه) ؛ `5d8f82a` → موفق (`50468807767`/`50468813664`).

## ۳‑ب. P-30 — ذخیرهٔ امن توکن (Approved مشروط، 2026-12-19)
**راستی‌آزمایی نسخه/سازگاری/مجوز:**
- pub.dev (API نسخه، بدون علامت stored-copy): `flutter_secure_storage` **11.2.0** (انتشار 2026-09-16)؛ SDK `>=3.8.0 <4.0.0`، Flutter `>=3.19.0` ⇒ سازگار با Flutter 3.38.5 / Dart 3.10.4؛ بدون برچسب retracted/discontinued/advisory؛ مجوز **BSD-3-Clause**؛ README: Android Keystore (RSA‑OAEP + AES‑GCM)، backup caveat، iOS accessibility.
- **اصلاح minSdk (2026-12-20):** مبنای طراحی Android **API 24** است، نه 23. changelog رسمی بسته (pub.dev/packages/flutter_secure_storage/changelog؛ صفحه بدون علامت stored-copy) برای **11.0.0 (2026-08-06)** می‌گوید: «Raised `minSdk` to 24 and `compileSdk` to 37»، با دلیل «Flutter 3.35 raised its own Android minimum to API 24». بخش Requirements در README صفحهٔ بسته هنوز مقدار قدیمی 23 را نشان می‌دهد؛ این ناسازگاری درونی خود بسته است و برای 11.2.0 ملاک changelog است. هر جا قبلاً `minSdk 23` آمده بود اصلاح شد. نکتهٔ مرتبط: `compileSdk 37` و (11.1.0) `checkUpgradeStatus()` برای گزارش از دست رفتن داده در ارتقای مستقیم major در طراحی scaffold/مهاجرت لحاظ شود.
- شواهد زندهٔ CI: `flutter pub get` نسخهٔ `11.2.0` و وابستگی‌های تراگذری را resolve کرد (`flutter_secure_storage_darwin 0.4.3`، `_linux 3.0.3`، `_platform_interface 2.1.1`، `_web 2.1.1`، `_windows 4.2.2`)؛ `flutter analyze`: بدون مشکل. وابستگی‌های تراگذری بخشی از همان بستهٔ مصوب‌اند؛ بستهٔ مستقل دیگری اضافه نشد.
- در `pubspec.yaml` نسخهٔ **دقیق** `11.2.0` (بدون `^`) آمد؛ `pubspec.lock` هنوز کامیت نشده (ر.ک. §۴).

**پیاده‌سازی:** `SecureKeyValue` (مرز باریک) + `PluginSecureKeyValue` (iOS: `first_unlock_this_device`)؛ `SecureTokenStore` با همان `TokenStore` (cache حافظه‌ای بعد از نوشتن موفق؛ خطای خواندن/جفت ناقص/نوشتن ناموفق ⇒ نشست نامعتبر و پاک‌سازی هر دو کلید؛ حذف‌ها مستقل و best-effort هستند و اگر پاک‌سازی native ناموفق باشد startup/clear با خطای عمومی fail-closed متوقف می‌شود)؛ `main.dart` آن را تزریق می‌کند؛ `InMemoryTokenStore` فقط تست. **Trade-off iOS:** `first_unlock_this_device` امکان refresh پس‌زمینه پس از اولین باز شدن قفل را می‌دهد و به دستگاه دیگر منتقل نمی‌شود؛ `unlocked` (پیش‌فرض افزونه) امن‌تر ولی refresh پس‌زمینه با قفل صفحه شکست می‌خورد.

**تست‌ها (واحد، با fake؛ بدون ابزار تست جدید):** ذخیره→restart→بازیابی، clear (logout)، clear با شکست حذف access و با شکست حذف refresh (هر دو حذف مستقل تلاش می‌شوند)، startup fail-closed در صورت شکست پاک‌سازی، rotation، شکست نوشتن، خطای خواندن (کلید Keystore باطل)، جفت ناقص، `toString` بدون مقدار، تست ایستا (نبود SharedPreferences/فایل/print در `lib`)، و در `api_client_test`: رد قطعی refresh ⇒ پاک‌سازی؛ خطای شبکهٔ refresh ⇒ حفظ توکن.

**نتیجهٔ CI (SHA `512105544b9ebfef92402cd1ecd46f3e8eb85cbd`، شاخهٔ PR #22):** flutter-ci push `50534482574` ✅، flutter-ci pull_request `50534487379` ✅، ci pull_request `50534487447` ✅؛ `analyze` بدون مشکل؛ `test`: «+31 ~1: All tests passed!». (اجرای اول `3233a38` روی تست ایستای من شکست خورد چون کامنت‌ها را هم اسکن می‌کرد؛ اصلاح شد.)

**محدودیت‌های صریح (ادعای production-ready نمی‌شود):**
- پروژهٔ native (`mobile/android`، `mobile/ios`) **در مخزن وجود ندارد**؛ بنابراین `allowBackup=false`، exclude داده‌های رمزشده، `minSdk 24`، و الزامات Keychain/entitlement **اعمال و آزمایش نشده**. ساخت پروژهٔ native (`flutter create`) تغییر بزرگ و جدا است و نیازمند تصمیم مالک.
- هیچ تست روی Android/iOS (emulator/دستگاه) اجرا نشده: kill/restart واقعی، backup/restore، reinstall، قفل دستگاه و `first_unlock_this_device` فقط با fake شبیه‌سازی شده‌اند؛ ماندگاری پس از reinstall در README افزونه «بیان نشده» است.
- `PluginSecureKeyValue` در CI فقط کامپایل/analyze می‌شود؛ فراخوانی native اجرا نشده است.
- تا اجرای تست دستگاه + پروژهٔ native، ورود production مسدود می‌ماند.

## ۴. کارهای باز / موانع تکمیل (حذف یا تأیید ضمنی نشده)
1. `pubspec.lock` کامیت نشده (resolve در CI انجام می‌شود ولی lock پین نشده).
2. `intl: any` (مطابق الگوی `flutter_localizations`)؛ پین/تأیید نسخه باز است.
3. وضعیت تأیید `flutter_lints ^6.0.0` (و `flutter_riverpod ^3.0.0` فراتر از P-01) باز است.
4. golden baseline تولید نشده؛ تست golden skip است (`--update-goldens --dart-define=RUN_GOLDEN=true` و کامیت baseline لازم است).
5. **P-30:** Approved مشروط و پیاده‌شده در کد (§۳‑ب)؛ مانع production باقی است: نبود پروژهٔ native و تست دستگاه Android/iOS؛ backup/minSdk اعمال نشده.
6. **P-31:** باز و تأییدنشده؛ دو گزینهٔ باز: (الف) ادامهٔ `dart:io` (توصیهٔ فعلی؛ نیازهای M2.7 پیاده و تست‌شده، بدون وابستگی جدید)، (ب) بستهٔ HTTP (`http` یا `dio`؛ سطح API/ابزار بیشتر با هزینهٔ وابستگی). HTTP فعلی `dart:io` است و تغییر نکرده.
7. **locale:** انتخاب کاربر فقط در حافظه است (ماندگاری نیازمند ذخیره‌ساز تأییدنشده)؛ `PATCH /me` برای `locale` فراخوانی نمی‌شود.
8. **PERF-27:** اندازه‌گیری روی دستگاه واقعی انجام نشده؛ تست integration/دستگاه نیست.
9. OQ-CAL / OQ-BRAND / OQ-SMS باز. Fake OTP فقط با `USE_FAKE_OTP=true` (پیش‌فرض false).
10. **timeout:** برای POST/PATCH، timeout یعنی نتیجهٔ سمت سرور نامعلوم (`ApiException.outcomeUnknown=true`) و retry خودکار ندارد؛ تکرار امن فقط با Idempotency-Key در مراحل مالی/رزرو؛ abort سمت کلاینت اثر سرور را لغو نمی‌کند.
