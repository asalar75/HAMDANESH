# ممیزی فنی PR #24 (native scaffold) و تعیین تکلیف PRهای M2.7

> **این ممیزی توسط خود Claude (عامل پیاده‌ساز) انجام شده است؛ formal independent review یا approval GitHub نیست** و جایگزین بازبینی انسانی/مستقل نمی‌شود. PR #24 Draft و ادغام‌نشده می‌ماند.
> **SHA ممیزی‌شده:** `20f762c8a6dfde7fd4bb14841a4063ec942236da` (base `003c2f484be97b72c186bed9ea7780c3d67f10f4`؛ ۷۰ فایل نسبت به base). دستور: Issue #18، کامنت `7883276905`.
> **شواهد مرزی:** build iOS و تست emulator/دستگاه **NOT RUN**؛ APK release با کلید debug امضا می‌شود (نه production)؛ هیچ ادعای production-ready نمی‌شود.

## ۱. روش
`git diff origin/hamdanesh-phase-02-m2.7...HEAD` (فایل‌های Android/iOS/workflow/lock/تست/مستندات)، مقایسهٔ محتوای فایل‌ها با مستندات نصب‌شدهٔ `flutter_secure_storage 11.2.0` (لاگ CI run `50567789895`/`50568043431`)، بازخوانی لاگ‌های CI (`aapt2` روی APK debug/release در run `50596378704`)، و `git merge-tree` برای تعارض PRها.

## ۲. تأییدشده (با شاهد)
| مورد | شاهد |
|---|---|
| شناسه | `android/app/build.gradle.kts:25` `applicationId="ir.hamdanesh.app"`؛ `namespace` و `MainActivity.kt` همان؛ `project.pbxproj`: `PRODUCT_BUNDLE_IDENTIFIER = ir.hamdanesh.app` سه‌بار (Debug/Release/Profile) و `…RunnerTests` سه‌بار. `aapt2`: `package: name='ir.hamdanesh.app'` |
| minSdk/compileSdk | `build.gradle.kts:29` `minSdk = 24`، `:11` `compileSdk = 37` صریح. `aapt2` (debug و release): `minSdkVersion:'24'`، `compileSdkVersion='37'`، `targetSdkVersion:'36'` |
| مجوز شبکه | `src/main/AndroidManifest.xml:3` INTERNET بیرون از `<application>`؛ APK release با `aapt2 dump permissions` تأیید شد |
| backup | Manifest خط 6–8: `allowBackup="false"` + `fullBackupContent` + `dataExtractionRules`؛ دو XML با نام‌های `FlutterSecureStorage.xml` و `FlutterSecureKeyStorage.xml` (از کد افزونه 11.2.0، پیکربندی پیش‌فرض) در `backup_rules.xml` و هر دو بخش `cloud-backup`/`device-transfer`؛ XML معتبر؛ `aapt2` سه attribute را در debug و release نشان داد |
| Keychain | `lib/core/auth/secure_key_value.dart`: `IOSOptions(accessibility: KeychainAccessibility.first_unlock_this_device)` (enum موجود در `apple_options.dart` نسخهٔ نصب‌شده) |
| iOS SPM | `project.pbxproj` خطوط 14، 51، 67، 85، 165: `FlutterGeneratedPluginSwiftPackage` (reference + product dependency)؛ از خروجی رسمی template همان SDK |
| lockfile | همهٔ منابع `hosted`/`https://pub.dev`؛ بدون path/git؛ `flutter_secure_storage 11.2.0`؛ `sdks: dart >=3.10.3, flutter >=3.38.4`؛ CI با `pub get --enforce-lockfile` موفق (lock با resolve یکسان) |
| workflow | `permissions: contents: read`؛ فقط `actions/checkout` پین‌شده روی SHA؛ بدون secret/cache/artifact؛ SDK رسمی پین‌شده؛ `JAVA_HOME_17_X64` از ران‌نر (بدون action) |
| وابستگی | `git diff` روی `pubspec.yaml`: فقط توضیح/کامنت؛ هیچ وابستگی افزوده نشد |

## ۳. یافته‌ها
| # | شدت | فایل/خط | شرح و اثر | بازتولید | وضعیت |
|---|---|---|---|---|---|
| F1 | **medium** | `mobile/ios/Runner/Info.plist` (پیش از اصلاح: بدون `CFBundleLocalizations`) | بسته iOS زبان‌های پشتیبانی‌شده (P-16: fa، en) را اعلام نمی‌کرد؛ طبق راهنمای localization فلاتر برای اعلام زبان‌ها به iOS/App Store لازم است. ریسک: رفتار زبان دستگاه/تنظیم زبان per-app روی iOS | grep روی Info.plist در `20f762c` | **اصلاح شد** (`fa`,`en` + تست `native_config_test.dart`)؛ رفتار واقعی روی iOS NOT RUN |
| F2 | low (مستندات) | `mobile/README.md` خط 3 و 9 | هنوز می‌گفت «پروژهٔ native/`pubspec.lock` نیست» | خواندن فایل در `20f762c` | **اصلاح شد** |
| F3 | **high** (ورود به production) | `build.gradle.kts:39` | release با `signingConfigs.getByName("debug")` امضا می‌شود (پیش‌فرض scaffold)؛ انتشار تصادفی آن اشتباه است | `grep signingConfig` | **باز؛ نیازمند تصمیم مالک** (کلید/Play App Signing/ CI secret تصمیم و تأیید می‌خواهد)؛ در مستندات NOT production است |
| F4 | **medium** (فرایندی) | `.github/workflows/flutter-native-ci.yml:7-13`، `flutter-ci.yml` (PR #22) | هیچ‌یک از دو workflow موبایل روی `main` یا PR به `main` trigger نمی‌شود (فقط شاخه‌های M2.7). پس از ادغام، CI Flutter اجرا نمی‌شود و `ci` بک‌اند آن را پوشش نمی‌دهد. دو workflow همپوشانی دارند (pub get/analyze/test) | خواندن `on:` | **باز؛ نیازمند تصمیم مالک** دربارهٔ trigger/ادغام workflowها (دامنهٔ P-32) |
| F5 | **medium** | `ios/Runner.xcodeproj` + `ios/Flutter/ephemeral/…` (ignored) | build iOS هرگز اجرا نشده؛ reference پکیج SPM به مسیر تولیدشده در زمان `flutter pub get`/build وابسته است | — | **NOT RUN** (ران‌نر macOS تأییدنشده) |
| F6 | medium | `lib/core/auth/secure_key_value.dart` + README افزونه | Keychain iOS ممکن است پس از حذف/نصب مجدد برنامه باقی بماند (نشست قدیمی)؛ پاک‌سازی first-run پیاده نشده | — | **باز؛ رفتار محصولی/امنیتی؛ نیازمند تصمیم** و تست دستگاه |
| F7 | low | `flutter-native-ci.yml:118-143` | حلقهٔ retry (۳ بار) برای 429 Maven روی هر شکست build اجرا می‌شود و می‌تواند شکست واقعی را با تأخیر نشان دهد (نه پنهان؛ شکست نهایی خطا می‌دهد) | run `50569269184` | پذیرفته‌شده؛ در صورت تمایل محدود به الگوی 429 |
| F8 | low | `android/gradle/wrapper/gradle-wrapper.properties:5` | `distributionUrl` بدون `distributionSha256Sum` (supply-chain) | خواندن فایل | باز؛ تصمیم/ابزار |
| F9 | info | `AndroidManifest.xml:5`، `Info.plist` | نام نمایشی `app`/`App` (خروجی scaffold)؛ نام/برند OQ-BRAND باز | — | باز (تصمیم مالک) |
| F10 | info | `pubspec.yaml` | `intl: any`، `flutter_lints ^6.0.0` همچنان بدون تأیید مستقل | — | باز (طبق دستور بدون تغییر) |

**قابل‌اعتبارسنجی‌نشده:** Keystore/Keychain واقعی، backup/restore، reinstall، قفل دستگاه، build iOS، امضای production، مجوز Play/App Store.

## ۴. جدول تصمیم PRهای باز (فقط پیشنهاد؛ هیچ PR بسته/ادغام/تغییر داده نشد)
| PR | HEAD | diff واقعی | وضعیت نسبت به #24 | پیشنهاد |
|---|---|---|---|---|
| #20 `hamdanesh-phase-02-m2.7` | `003c2f4` | کد/مستندات اسکلت Flutter (۳۴ فایل نسبت به main) | **پایهٔ #24**؛ #24 همهٔ commitهای #20 را دارد (+native) | لازم و مستقل؛ ادغام اول (یا #24 را بر اساس آن). با ادغام #20 در main، base #24 باید به `main` تغییر کند |
| #22 `ci/flutter-m2.7` | `84a396c` | فقط `.github/workflows/flutter-ci.yml` (+۶۳ خط) | `merge-tree` با #24 بدون تعارض؛ **همپوشانی کارکردی** با job `flutter` در `flutter-native-ci.yml` | بدون تصمیم F4 حذف/ادغام نشود؛ یا workflow واحد تعمیم‌یافته (trigger به main) جایگزین هر دو شود — تصمیم مالک |
| #23 `…decision-report` | `8a98e51` | دو فایل مستند (گزارش تصمیم P-30/P-31 + CHANGELOG)، base main | بدون تعارض با #24؛ §۷ «طرح scaffold native» اکنون **تاریخی** (اجرا شد در #24) | مستندات معتبر برای P-31؛ پس از ادغام باید §۷ به تاریخی/ارجاع به #24 برچسب بخورد |
| #21 `…docs-sync` | `f979cae` | فقط `NEXT.md` (+3/−3) | **تعارض محتوایی `NEXT.md` با #24** (هر دو آن را ویرایش کرده‌اند) | NEXT.md در #24 به‌روزتر است؛ #21 عملاً منسوخ مگر با حل تعارض؛ بدون بسته‌شدن فعلاً |
| #4 | `9183669` | — | دست‌نخورده (دستور) | — |

ترتیب پیشنهادی ادغام (فقط پس از تأیید صریح مالک): #20 → #24 (retarget به main) و تعیین تکلیف #22/F4؛ #23 مستقل؛ #21 پس از تصمیم.

## ۵. اصلاحات این چرخه (در محدودهٔ مصوب)
F1 (CFBundleLocalizations fa/en + تست) و F2 (README). بقیه به‌دلیل نیاز به تصمیم/ابزار/دستگاه اصلاح نشدند. کد وابستگی/P-31/locale/OQ تغییر نکرد.

## ۶. پیگیری F7/F8 (دستور Issue #18، کامنت `7883768724`)
- **F7 — اصلاح شد:** retry در `flutter-native-ci.yml` فقط وقتی تکرار می‌شود که لاگ build دقیقاً `Received status code 429` داشته باشد (همان خط شکست واقعی run `50569269184`)؛ هر شکست دیگر (پیکربندی، compile، resolve نامرتبط، mismatch checksum) بی‌درنگ fail می‌شود؛ retry واقعی تا ۳ بار و با پیام قابل مشاهده. exit code با `set -o pipefail` + `tee` حفظ می‌شود.
- **F8 — اصلاح شد:** `distributionSha256Sum` برای `gradle-8.14-all.zip` در `gradle-wrapper.properties` افزوده شد. مقدار از صفحهٔ رسمی `https://gradle.org/release-checksums/` (ورودی دقیق 8.14، نوع Complete/-all) گرفته شد؛ **توجه:** ابزار خواندن وب این صفحه را به‌صورت «stored copy» برگرداند و فایل `.sha256` رسمی را به‌صورت باینری/placeholder (غیرقابل خواندن) نمایش داد، پس اعتبارسنجی مستقل در CI انجام می‌شود: گام «Verify pinned Gradle wrapper checksum…» همان zip رسمی را از `distributionUrl` دانلود و SHA-256 را با مقدار پین‌شده مقایسه می‌کند (mismatch ⇒ شکست)، و Gradle wrapper نیز هنگام دانلود همان را می‌سنجد و تست `native_config_test.dart` وجود مقدار را کنترل می‌کند. مقدار از منبع ثالث کپی نشد.
- بدون تغییر: dependency، secret، signing، trigger، locale، P-31، OQ، برند، Keychain.
