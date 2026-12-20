# گزارش M2.7 — اسکلت Flutter (Draft؛ P-30 در کد پیاده‌شده، پذیرش production مسدود)

> **وضعیت جاری (2026-12-20؛ PR #24 Draft/ادغام‌نشده):** اسکلت native واقعی Android/iOS (با wiring افزونه‌های iOS از طریق SPM) و `pubspec.lock` اصیل در PR #24 ثبت شده‌اند؛ مجوز INTERNET در manifest اصلی است و در APK release با `aapt2` تأیید شده است. Flutter 3.38.5 / Dart 3.10.4، analyze بدون ایراد، `+41 ~1` (۴۱ موفق، فقط golden skip مستند)، Android debug و release build موفق. iOS build و تست دستگاه/emulator **NOT RUN**؛ release با debug signing است (نه production)؛ production-ready ادعا نمی‌شود. P-31، `intl: any`، `flutter_lints`، golden baseline و ماندگاری locale باز؛ formal review ثبت نشده.
>
> **تفکیک دو مفهوم SHA (شواهد جاری، هر چهار Run):**
> - **کد/native اعتبارسنجی‌شده:** `94b9c4c31b2c4b3c1df91991342e0c76b88a61b3` — Flutter native push `50581226411` ✅ / pull_request `50581231094` ✅ (۲/۲ job)؛ backend push `50581226423` ✅ / pull_request `50581231067` ✅ (۵/۵).
> - **HEAD docs-only (فقط مستندات تغییر کرد):** `c817f06b0247136c4126a7bf9c0a5979d0d24873` — Flutter native push `50594868740` ✅ / pull_request `50594873009` ✅ (۲/۲ job)؛ backend push `50594868721` ✅ / pull_request `50594872998` ✅ (۵/۵)؛ Flutter `+41 ~1`.
> - کامیت‌های docs بعدی SHA خود را فقط در توضیح PR #24 و کامنت‌های GitHub ثبت می‌کنند (فایل نمی‌تواند SHA کامیت خودش را داشته باشد). SHAهای قدیمی‌تر (`e926735`، `874b4e3`، `b5fc85d`، `c00d57b`، `afe428a`) **تاریخی/مرحله‌ای** هستند.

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
| 09 | دسته‌بندی وابستگی‌ها: `flutter`/`flutter_localizations`/`flutter_test` از SDK؛ `flutter_riverpod ^3.0.0` طبق P-01 (Approved؛ constraint دقیق بدون lock پین نشده)؛ `intl: any` بدون pin و وضعیت نسخه **باز**؛ `flutter_lints ^6.0.0` **تأیید مستقل ندارد** (Approved تلقی نمی‌شود)؛ `pubspec.lock` در PR #24 تولید و commit شده؛ نسخه‌های resolved در lock قابل بازتولیدند، اما constraintهای باز `intl: any` و `flutter_lints ^6.0.0` نیازمند تصمیم جدا هستند. P-32 فقط CI را تأیید می‌کند، نه هیچ بسته‌ای |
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
- در `pubspec.yaml` نسخهٔ **دقیق** `11.2.0` (بدون `^`) آمده؛ `pubspec.lock` اصیل با Flutter 3.38.5 تولید و در PR #24 commit شده است (ر.ک. §۳‑پ).

**پیاده‌سازی:** `SecureKeyValue` (مرز باریک) + `PluginSecureKeyValue` (iOS: `first_unlock_this_device`)؛ `SecureTokenStore` با همان `TokenStore` (cache حافظه‌ای بعد از نوشتن موفق؛ خطای خواندن/جفت ناقص/نوشتن ناموفق ⇒ نشست نامعتبر و پاک‌سازی هر دو کلید؛ حذف‌ها مستقل و best-effort هستند و اگر پاک‌سازی native ناموفق باشد startup/clear با خطای عمومی fail-closed متوقف می‌شود)؛ `main.dart` آن را تزریق می‌کند؛ `InMemoryTokenStore` فقط تست. **Trade-off iOS:** `first_unlock_this_device` امکان refresh پس‌زمینه پس از اولین باز شدن قفل را می‌دهد و به دستگاه دیگر منتقل نمی‌شود؛ `unlocked` (پیش‌فرض افزونه) امن‌تر ولی refresh پس‌زمینه با قفل صفحه شکست می‌خورد.

**تست‌ها (واحد، با fake؛ بدون ابزار تست جدید):** ذخیره→restart→بازیابی، clear (logout)، clear با شکست حذف access و با شکست حذف refresh (هر دو حذف مستقل تلاش می‌شوند)، startup fail-closed در صورت شکست پاک‌سازی، rotation، شکست نوشتن، خطای خواندن (کلید Keystore باطل)، جفت ناقص، `toString` بدون مقدار، تست ایستا (نبود SharedPreferences/فایل/print در `lib`)، و در `api_client_test`: رد قطعی refresh ⇒ پاک‌سازی؛ خطای شبکهٔ refresh ⇒ حفظ توکن.

**نتیجهٔ CI (SHA `512105544b9ebfef92402cd1ecd46f3e8eb85cbd`، شاخهٔ PR #22):** flutter-ci push `50534482574` ✅، flutter-ci pull_request `50534487379` ✅، ci pull_request `50534487447` ✅؛ `analyze` بدون مشکل؛ `test`: «+31 ~1: All tests passed!». (اجرای اول `3233a38` روی تست ایستای من شکست خورد چون کامنت‌ها را هم اسکن می‌کرد؛ اصلاح شد.)

**محدودیت‌های صریح (ادعای production-ready نمی‌شود):**
- **وضعیت تاریخی در زمان ثبت این بخش (2026-12-19):** پروژهٔ native هنوز وجود نداشت. این مانع با PR #24 رفع شد؛ وضعیت فعلی و شواهد در §۳‑پ و اصلاحیهٔ پایانی این گزارش ثبت شده است.
- هیچ تست روی Android/iOS (emulator/دستگاه) اجرا نشده: kill/restart واقعی، backup/restore، reinstall، قفل دستگاه و `first_unlock_this_device` فقط با fake شبیه‌سازی شده‌اند؛ ماندگاری پس از reinstall در README افزونه «بیان نشده» است.
- `PluginSecureKeyValue` در CI فقط کامپایل/analyze می‌شود؛ فراخوانی native اجرا نشده است.
- **مانع فعلی production:** تست واقعی دستگاه/emulator و build iOS هنوز انجام نشده‌اند؛ پروژهٔ native اکنون در PR #24 موجود است. تا تأیید native runtime روی پلتفرم‌های هدف، ورود production مسدود می‌ماند.

## ۳‑پ. اسکلت native (شاخه/PR #24؛ Draft، جدا از #20 و #22)
**منشأ (provenance) فایل‌ها — بدون نوشتن دستی:** sandbox عامل Flutter و دسترسی به pub.dev ندارد؛ بنابراین یک workflow موقت (فقط `contents: read`، همان `checkout` پین‌شده و همان SDK رسمی پین‌شدهٔ P-32، بدون action/secret/artifact جدید) روی Flutter **3.38.5 / Dart 3.10.4** اجرا شد: `flutter pub get` و سپس `flutter create --platforms=android,ios --org ir.hamdanesh --project-name app .` در یک کپی موقت (تا `applicationId = ir.hamdanesh.app` تولید شود؛ `pubspec.yaml`/`lib` موجود دست‌نخورده ماند) و خروجی به‌صورت tar.gz/base64 در لاگ چاپ شد (run `50567629143`). SHA-256 بستهٔ چاپ‌شده با فایل رمزگشایی‌شده برابر بود (`native.tgz` = `87dfc7d9…c2adb`، `lock.tgz` = `a21ba80e…971ec`؛ `pubspec.lock` = `297ff1c3…ecc5`). همان workflow موقت پس از استفاده حذف شد. فایل‌های ignore‌شده/IDE (`local.properties`، `GeneratedPluginRegistrant`، `ios/Flutter/ephemeral`، `*.iml`، `.idea`، `gradlew*`/`gradle-wrapper.jar`) کامیت نشدند.

**تغییرات دستی روی خروجی تولیدشده (فقط پیکربندی):** `compileSdk = 37` و `minSdk = 24` صریح (به‌جای `flutter.compileSdkVersion/minSdkVersion`)؛ `android:allowBackup="false"` + `fullBackupContent` + `dataExtractionRules`؛ دو فایل `res/xml`؛ حذف TODO شناسه. `label` برنامه همان مقدار تولیدشدهٔ `app` است (نام/برند: OQ-BRAND باز).

**شناسه‌ها:** Android `applicationId` و `namespace` = `ir.hamdanesh.app`؛ iOS `PRODUCT_BUNDLE_IDENTIFIER = ir.hamdanesh.app` در Debug/Release/Profile و `ir.hamdanesh.app.RunnerTests` برای هدف تست. هدف استقرار iOS `13.0` (همان `s.ios.deployment_target` افزونهٔ `flutter_secure_storage_darwin 0.4.3`).

**Android backup (مطابق منبع نصب‌شدهٔ 11.2.0 در pub-cache CI):** README افزونه: `allowBackup=false` و exclude فایل‌های SharedPreferences (خطای `Failed to unwrap key`). نام‌ها از کد افزونه (پیکربندی پیش‌فرض، بدون `storageNamespace`/`sharedPreferencesName` سفارشی): دادهٔ رمزشده `FlutterSecureStorage.xml` و کلید wrap‌شده `FlutterSecureKeyStorage.xml`. هر دو در `backup_rules.xml` (Android ≤11) و در هر دو بخش `cloud-backup` و `device-transfer` از `data_extraction_rules.xml` (Android 12+) exclude شدند؛ XML با parser معتبر بود و `aapt2` روی APK ساخته‌شده `allowBackup=false` و ارجاع هر دو منبع را تأیید کرد. اگر در آینده `storageNamespace` یا نام سفارشی افزوده شود باید قواعد به‌روز شود.

**iOS Keychain:** enum نصب‌شده (`apple_options.dart`) شامل `passcode`, `unlocked`, `unlocked_this_device`, `first_unlock`, `first_unlock_this_device` است. انتخاب: **`first_unlock_this_device`** (`kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly`): refresh پس‌زمینه پس از اولین باز شدن قفل کار می‌کند و آیتم در backup/iCloud/انتقال دستگاه منتقل نمی‌شود. Trade-off: ضعیف‌تر از `unlocked*` (در دسترس بودن پس از اولین unlock تا reboot)، و `passcode` به وجود گذرواژهٔ دستگاه وابسته و برای کاربران بدون آن شکست می‌خورد. Keychain در iOS ممکن است پس از حذف/نصب مجدد برنامه باقی بماند (ر.ک. README افزونه)؛ رفتار واقعی روی دستگاه **NOT RUN**.

**CI (`.github/workflows/flutter-native-ci.yml`، فقط روی شاخهٔ native):** `flutter pub get --enforce-lockfile` (lock کامیت‌شده باید با resolve یکسان باشد)، `gen-l10n`، `analyze`، `flutter test` (شامل `native_config_test.dart`: شناسه‌ها، minSdk/compileSdk، backup، Keychain) پیش از `pub get` فعال‌سازی Swift Package Manager (`flutter config --enable-swift-package-manager`)، و job جدا (id: `android`، عنوان «Android debug and release build») که `flutter build apk --debug` و `flutter build apk --release` را می‌سازد و manifest هر دو APK را با `aapt2` بررسی می‌کند (برای release: `aapt2 dump permissions` باید `android.permission.INTERNET` را نشان دهد؛ همچنین package/SDK/backup flags)؛ build release با کلید debug پیش‌فرض scaffold امضا می‌شود (production signing نیست). JDK: Gradle 8.14/Kotlin 2.2 با JDK 25 پیش‌فرض ران‌نر شکست خورد (`What went wrong: 25.0.5.1`)؛ با JDK 17 از پیش نصب‌شدهٔ ران‌نر (`JAVA_HOME_17_X64`، بدون action جدید) حل شد.

**[تاریخی/مرحله‌ای — نه نتیجهٔ نهایی؛ فقط debug، پیش از INTERNET/SPM] نتایج (SHA کد `e92673537f572a7df74e3cc13583aede5e47d88b`):** flutter-native-ci push `50568690839` ✅ و pull_request `50568695695` ✅ (analyze: No issues found؛ تست: «+39 ~1: All tests passed!» = 33 تست قبلی + 6 تست جدید، 1 golden skip قدیمی و توضیح‌داده‌شده؛ Android debug APK ساخته شد؛ aapt2: `package: name='ir.hamdanesh.app'`, `compileSdkVersion='37'`, `allowBackup=false`). ci بک‌اند push `50568690837` ✅ / pull_request `50568695712` ✅. **iOS build: NOT RUN** (ران‌نر macOS تأیید نشده). **تست emulator/دستگاه (Keystore/Keychain، backup/restore، reinstall، قفل دستگاه): NOT RUN.** AGP 8.11.1 با `compileSdk 37` بدون خطا ساخت (در لاگ هشدار compileSdk یافت نشد). minSdk 24 با تست استاتیک و `build.gradle.kts` پوشش داده شده است.

**[تاریخی/مرحله‌ای — پیش از SPM] اصلاح بازبینی مالک (2026-12-20، HEAD بررسی‌شده `874b4e3`؛ نتیجهٔ مرحله‌ای روی `b5fc85d`):** `android.permission.INTERNET` فقط در manifest‌های debug/profile بود و در `src/main/AndroidManifest.xml` نبود (build release بدون شبکه). اصلاح: `<uses-permission android:name="android.permission.INTERNET"/>` در manifest اصلی (بیرون از `application`)؛ مجوزهای debug/profile حذف نشد؛ تست `native_config_test.dart` جدید؛ CI حالا `flutter build apk --release` را هم می‌سازد (release با کلید debug امضا می‌شود چون پیش‌فرض `flutter create` است؛ فقط اعتبارسنجی manifest است، نه build production) و با `aapt2 dump permissions` وجود INTERNET را در **APK release** بررسی می‌کند. نتیجه روی SHA `b5fc85d1fb1fb6763124bb3cc76954b23c8e4ffa`: flutter-native-ci push `50576871958` ✅ و pull_request `50576875714` ✅؛ «+40 ~1: All tests passed!»؛ `app-release.apk` ساخته شد و aapt2 `uses-permission: name='android.permission.INTERNET'` را نشان داد؛ `allowBackup=false` در APK release هم تأیید شد؛ بک‌اند `ci` push `50576871973` ✅ / pull_request `50576875679` ✅. (نتایج پیشین روی `e926735`/`874b4e3` مربوط به پیش از این اصلاح‌اند.)

## ۴. کارهای باز / موانع تکمیل (حذف یا تأیید ضمنی نشده؛ وضعیت جاری PR #24)
1. `pubspec.lock` در شاخهٔ native (PR #24) با `flutter pub get` روی Flutter 3.38.5 تولید و commit شد (§۳‑پ)؛ در #20/#22 مستقل از این PR وجود ندارد، چون PR #24 هنوز ادغام نشده است.
2. `intl: any` (مطابق الگوی `flutter_localizations`)؛ پین/تأیید نسخه باز است.
3. وضعیت تأیید `flutter_lints ^6.0.0` (و `flutter_riverpod ^3.0.0` فراتر از P-01) باز است.
4. golden baseline تولید نشده؛ تست golden skip است (`--update-goldens --dart-define=RUN_GOLDEN=true` و کامیت baseline لازم است).
5. **P-30:** Approved مشروط و پیاده‌شده در کد (§۳‑ب)؛ پروژهٔ native و تنظیمات backup/minSdk/INTERNET در PR #24 آمده (§۳‑پ) و CI Android debug/release موفق است؛ مانع production باقی است: تست دستگاه/emulator Android/iOS و build iOS (NOT RUN).
6. **P-31:** باز و تأییدنشده؛ دو گزینهٔ باز: (الف) ادامهٔ `dart:io` (توصیهٔ فعلی؛ نیازهای M2.7 پیاده و تست‌شده، بدون وابستگی جدید)، (ب) بستهٔ HTTP (`http` یا `dio`؛ سطح API/ابزار بیشتر با هزینهٔ وابستگی). HTTP فعلی `dart:io` است و تغییر نکرده.
7. **locale:** انتخاب کاربر فقط در حافظه است (ماندگاری نیازمند ذخیره‌ساز تأییدنشده)؛ `PATCH /me` برای `locale` فراخوانی نمی‌شود.
8. **PERF-27:** اندازه‌گیری روی دستگاه واقعی انجام نشده؛ تست integration/دستگاه نیست.
9. OQ-CAL / OQ-BRAND / OQ-SMS باز. Fake OTP فقط با `USE_FAKE_OTP=true` (پیش‌فرض false).
10. **timeout:** برای POST/PATCH، timeout یعنی نتیجهٔ سمت سرور نامعلوم (`ApiException.outcomeUnknown=true`) و retry خودکار ندارد؛ تکرار امن فقط با Idempotency-Key در مراحل مالی/رزرو؛ abort سمت کلاینت اثر سرور را لغو نمی‌کند.


## اصلاحیهٔ وضعیت جاری PR #24 (2026-12-20؛ مرجع نهایی)

بندهای پیشین این گزارش که native project یا lockfile را «موجود نیست/commit نشده» می‌خوانند، snapshot تاریخی پیش از اجرای PR #24 هستند و برای وضعیت جاری معتبر نیستند. مرجع جاری این اصلاحیه و HEAD زیر است:

- **PR/branch:** #24، `hamdanesh-phase-02-m2.7-native`، Draft و ادغام‌نشده؛ HEAD اعتبارسنجی‌شده `94b9c4c31b2c4b3c1df91991342e0c76b88a61b3` (۲۰ commit، ۷۰ فایل در زمان بازبینی؛ کامیت‌های docs پس از آن فقط مستندات‌اند).
- **رفع ایراد شبکه:** `android.permission.INTERNET` در `mobile/android/app/src/main/AndroidManifest.xml` در سطح manifest و بیرون از `<application>` اضافه شده؛ تست ایستای `mobile/test/native_config_test.dart` آن را بررسی می‌کند. در APK release نیز `aapt2 dump permissions` مجوز را تأیید کرده است.
- **Android CI:** `flutter build apk --debug` و `flutter build apk --release` موفق؛ APK release با package `ir.hamdanesh.app`، `minSdk 24`، `compileSdk 37`، `INTERNET` و `allowBackup=false` تأیید شده. Release با debug signing key پیش‌فرض scaffold امضا شده و **production signing نیست**.
- **Flutter CI روی HEAD دقیق:** `flutter-native-ci` push Run `50581226411` و pull_request Run `50581231094` هر دو success (۲/۲ job: «Flutter analyze, tests and native config checks» و job Android)؛ `flutter pub get --enforce-lockfile` و `gen-l10n` موفق، `flutter analyze` بدون issue، تست `+41 ~1` (۴۱ موفق و یک golden skip مستند). Flutter `3.38.5` / Dart `3.10.4`. Android debug و release build موفق؛ `aapt2` روی APK release مجوز `INTERNET` و package/SDK/backup flags را بررسی کرده است.
- **Backend CI روی همان HEAD:** push Run `50581226423` و pull_request Run `50581231067` هر دو success، هرکدام ۵/۵ job.
- **iOS و دستگاه:** build iOS، simulator/emulator و دستگاه فیزیکی **NOT RUN** (macOS runner/device approval unavailable). بنابراین Keychain/Keystore، backup/restore، reinstall و lifecycle واقعی هنوز runtime-verified نیستند.
- **محدودیت‌های خارج از دامنهٔ این اصلاح:** P-31، `intl: any`، `flutter_lints ^6.0.0`، golden baseline، locale persistence و OQ-CAL/BRAND/SMS باز می‌مانند. این PR آن‌ها را ضمنی تأیید یا حل نمی‌کند.
- **تصمیم merge:** هیچ merge انجام نشده؛ PR #24 همچنان Draft است و منتظر بازبینی/مجوز نهایی مالک می‌ماند.


## تکمیل wiring افزونه‌های iOS با Swift Package Manager (2026-12-20)

بازبینی کامل diff نشان داد پروژهٔ Xcode اولیه، با وجود native scaffold، فاقد reference به پکیج FlutterGeneratedPluginSwiftPackage بود؛ Flutter 3.38.5 در template خود این اتصال را پشت feature flag قرار می‌دهد و default خاموش است. این برای افزونهٔ Keychain یک نقص واقعی بود. اصلاح با خروجی **تولیدشدهٔ رسمی** انجام شد، نه نوشتن دستی:
- روی SDK پین‌شده Flutter 3.38.5 / Dart 3.10.4، در workflow موقت فقط read-only، `flutter config --enable-swift-package-manager` و سپس `flutter create --platforms=ios --org ir.hamdanesh --project-name app .` در کپی موقت اجرا شد (Run `50580349683`). از PBX تولیدشده فقط اتصال‌های SPM (local package reference و product dependency) به project موجود منتقل شد؛ شناسهٔ تأییدشده و تنظیمات target حفظ شدند. این template از SPM استفاده می‌کند و Podfile ندارد؛ این با template رسمی همان SDK تطبیق داده شد.
- workflow موقت exporter حذف شد؛ هیچ action/package/secret/service جدیدی باقی نماند.
- workflow پایدار `.github/workflows/flutter-native-ci.yml` اکنون پیش از `flutter pub get --enforce-lockfile`، SPM را enable می‌کند. تست `native_config_test.dart` وجود `FlutterGeneratedPluginSwiftPackage`، `XCLocalSwiftPackageReference` و `XCSwiftPackageProductDependency` را بررسی می‌کند.
- **[تاریخی/مرحله‌ای — HEAD میانی؛ شواهد نهایی در بخش «اصلاحیهٔ وضعیت جاری»]** روی HEAD `afe428af436b42b8ce6cf1e953d925417a3340b5`: Flutter native push Run `50580534864` و pull_request Run `50580536087` هر دو success؛ analyze clean و تست `+41 ~1` (۴۱ موفق، golden skip مستند)؛ Android debug/release و aapt2 checks موفق. Backend push `50580534771` و pull_request `50580536195` هر دو success، ۵/۵ job.
- iOS build و تست واقعی دستگاه همچنان NOT RUN؛ با این حال Xcode project اکنون مسیر plugin integration را به‌صورت ایستا و در Flutter CI پوشش می‌دهد. تست macOS واقعی همچنان قبل از production لازم است.
