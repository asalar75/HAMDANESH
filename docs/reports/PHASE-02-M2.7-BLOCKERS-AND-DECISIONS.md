# گزارش تصمیم‌محور M2.7 — P-30 (Approved مشروط)، P-31 (باز) و موانع باقی‌مانده

> **نوع سند:** فقط مستندات و پیشنهاد. **به‌روزرسانی (snapshot تاریخی، 2026-12-20):** مالک **P-30 را مشروط تأیید کرد** (تاریخ تصمیم طبق `docs/DECISIONS.md`: **2026-12-19**) (`flutter_secure_storage 11.2.0`؛ Issue #18، کامنت `7869869420`) و کد آن در PR #20 پیاده شد؛ وضعیت: **Approved مشروط / پیاده‌سازی ناقص** (§۲). **وضعیت جاری پس از این snapshot:** PR #24 (`3eae23de79608b7ef672c8a600b3794f8092661d`، Draft) scaffold بومی و `pubspec.lock` را اضافه کرده است؛ تست دستگاه/emulator، backup/restore/reinstall و build iOS **NOT RUN**؛ §۴ ردیف ۱/۸/۹، §۶ و §۷ تاریخی‌اند و برچسب خورده‌اند. **P-31 باز و تأییدنشده** است. این سند هیچ کد/dependency/lockfile/workflow تغییر نمی‌دهد. OQ-CAL، OQ-BRAND و OQ-SMS باز؛ M2.8 و Phase 03 شروع نشده.

## ۰. SHA مبنا
**snapshot تاریخی — لحظهٔ نگارش (2026-12-20، پس از P-30)؛ HEADهای جاری: #20 `003c2f4`، #22 `84a396c`، #24 `3eae23d` (۳۳ تست روی #20/#22؛ ۴۳ تست + ۱ skip روی #24):**
| مورد | مقدار |
|---|---|
| `main` | `c3607694a086beb3556aead8abf31a2492b541c2` |
| PR #20 (Draft) | [تاریخی] `ab8b9f5b66cd408665f864a5d1cc0afb42ab0cd3` در لحظهٔ بازبینی؛ ci push `50534718540`، pull_request `50534724686` ✅ (HEADهای بعدی در کامنت‌های PR) |
| PR #22 (Draft؛ base = شاخهٔ PR #20) | [تاریخی] `24a40e50b08eef3a21b7cdc77d93d5ef1b269b56`؛ Flutter push `50534726971`، pull_request `50534730927` ✅؛ CI عمومی `50534730923` ✅؛ analyze بدون مشکل؛ ۳۱ تست + ۱ golden skip |
| PR #21 / #23 / #24 | Draft |
| PR #4 | `9183669b75ffc10c6854e3e9e93fac5f25d6a0f5` — دست‌نخورده |

**سابقهٔ مبنای اولیهٔ این گزارش (2026-12-19، قبل از P-30):** PR #20 `c445d74`، PR #22 `3ae5149`، ۲۰ تست + ۱ skip، Flutter 3.38.5 (SHA SDK `f6ff1529fd6d8af5f706051d9251ac9231c83407`) / Dart 3.10.4. pubspec: `sdk ^3.9.0`، `flutter_riverpod ^3.0.0`، `intl: any`، `flutter_lints ^6.0.0`، بدون lock (در آن زمان)؛ از آن زمان فقط `flutter_secure_storage: 11.2.0` (pin دقیق) اضافه شد.

## ۱. محدودیت روش و کیفیت منابع (صادقانه)
- محیط عامل به `pub.dev` و `storage.googleapis.com` دسترسی مستقیم ندارد؛ بنابراین روش دریافت همهٔ منابع یکسان نبود. برای P-30، صفحهٔ رسمی API نسخه، changelog و license در pub.dev هنگام بازبینی بدون برچسب `stored copy` دریافت شدند و CI نیز resolve واقعی نسخهٔ 11.2.0 را نشان داد؛ این‌ها مبنای ادعاهای نسخه/SDK/مجوز در §۵‑الف هستند، نه ادعای دسترسی مستقیم محیط عامل به registry. صفحات README و مقایسهٔ گزینه‌های دیگر (از جمله `http`، `dio` و `biometric_storage`) cache/قدیمی یا کوتاه‌شده‌اند و در §۵‑ب جدا شده‌اند؛ پیش از هر تصمیم دربارهٔ آن‌ها باید منبع رسمی روز دوباره بررسی شود.
- هیچ بسته‌ای نصب یا در `pubspec` اضافه نشد و هیچ API بسته‌ها اجرا نشد؛ ادعاهای رفتاری زیر از README/changelog رسمی بسته‌هاست، نه از آزمایش.
- جزئیات پشتیبان‌گیری iOS، ماندگاری پس از نصب مجدد و رفتار دقیق نسخهٔ 11 در README نیامده («بیان نشده») و باید در طراحی تست دستگاه بررسی شود.

## ۲. P-30 — ذخیره‌سازی امن access/refresh token
**نیاز قطعی (SECURITY.md §8):** Keychain (iOS) / Keystore (Android)؛ توکن هرگز در حافظهٔ ماندگار عادی، فایل ساده یا SharedPreferences نباشد. `InMemoryTokenStore` فعلی فقط موقتی و **مانع احراز هویت production** است.

### جدول مقایسه
| معیار | **A. `flutter_secure_storage`** | **B. `biometric_storage`** | **C. افزونهٔ داخلی (platform channel خودی)** |
|---|---|---|---|
| نسخهٔ ثبت‌شده | 11.2.0 (انتشار 2026-09-16)؛ نسخه‌های اخیر: 10.3.4، 10.3.3، 11.1.1، 11.1.0 | 5.0.1 پایدار (2024-02-03)؛ 6.0.0-dev.\* پیش‌انتشار (تا 2026-11-10) | — (نوشتهٔ تیم) |
| منبع رسمی | pub.dev/packages/flutter_secure_storage؛ مخزن github.com/mogol/flutter_secure_storage | pub.dev/packages/biometric_storage؛ github.com/authpass/biometric_storage | مستندات Apple Keychain / Android Keystore |
| مجوز | BSD-3-Clause (صفحهٔ license در pub.dev) | MIT | مالکیت خودی |
| محدودیت SDK | Dart ≥3.8.0 <4، Flutter ≥3.19.0 (سازگار با Dart 3.10.4 فعلی CI) | Dart ≥3.2.0، Flutter ≥2.8.0 | — |
| iOS | Keychain؛ accessibility: `unlocked` (پیش‌فرض)، `first_unlock`، `first_unlock_this_device` | بله، با تمرکز بر احراز بیومتریک | قابل‌پیاده‌سازی |
| Android | Keystore: کلید پوشش‌دهنده RSA-OAEP(SHA-256) + رمز AES-GCM؛ **minSdk 24** (changelog رسمی 11.0.0؛ README هنوز 23 نشان می‌دهد)؛ `EncryptedSharedPreferences` «دیگر توصیه نمی‌شود» | Keystore با الزام بیومتریک (اجباری‌شدن احراز تعاملی برای هر خواندن) | قابل‌پیاده‌سازی |
| مناسب refresh token بدون دخالت کاربر | **بله** | **خیر/نامناسب** (هر دسترسی ممکن است prompt بیومتریک بخواهد؛ بازیابی نشست در پس‌زمینه شکسته می‌شود) | بله |
| تست‌پذیری | interface تعویض‌پذیر (`TokenStore`)؛ بدون بستهٔ mock؛ تست‌ها با `Fake`/`Transport` دستی (`mocktail` در `mobile/pubspec.yaml` شاخه‌های #20 `003c2f4` و #24 `3eae23d` وجود ندارد) | مشابه | کامل ولی هزینهٔ زیاد |
| نگهداری/وضعیت | فعال (چند انتشار در 2026-09)؛ مخزن غیرآرشیو؛ 13 issue و 16 PR باز (نمونهٔ cache) | آخرین پایدار 2024؛ فقط dev-release جدید | بار نگهداری روی ما |
| ریسک‌های شناخته‌شده | Backup اندروید می‌تواند `InvalidKeyException: Failed to unwrap key` بسازد؛ نیازمند `allowBackup=false`/exclude؛ وب «تجربی»؛ مهاجرت اجباری v9→v10؛ ماندگاری پس از reinstall «بیان نشده» | وابستگی `ffi`/`win32`، پایدار قدیمی | ریسک رمزنگاری خودساخته؛ بالاترین ریسک امنیتی |

### وضعیت: **Approved مشروط (2026-12-19؛ طبق `docs/DECISIONS.md`)** — گزینهٔ A انتخاب و در کد پیاده شد؛ پیاده‌سازی ناقص (تست دستگاه/emulator و backup/reinstall؛ scaffold و lock در #24)
متن پیشنهاد اولیه (برای سابقه):
`flutter_secure_storage` با لایهٔ `TokenStore` فعلی به‌عنوان تنها نقطهٔ ورود؛ پیکربندی پیشنهادی: iOS `first_unlock_this_device` (بدون انتقال به دستگاه دیگر، دسترسی پس از اولین باز شدن قفل برای refresh در پس‌زمینه)، Android: `allowBackup=false` و exclude فایل‌های افزونه، `minSdk ≥ 24`.
- **تأیید مالک:** داده شد (مشروط). **وضعیت معیارها (جاری، بر پایهٔ #24 `3eae23d`):** (۱)، (۲)، (۴) با تست ایستا/fake در CI پوشش داده شده‌اند؛ (۶) `pubspec.lock` در #20 غایب و در #24 موجود است (CI با `--enforce-lockfile`)؛ (۳) تست دستگاه/emulator و (۵) رفتار backup/restore/reinstall **NOT RUN** (قواعد backup فقط پیکربندی و با `aapt2` در APK بررسی شده، نه آزمون رفتاری)؛ build iOS **NOT RUN**.
- **معیار پذیرش (قابل آزمون):** (۱) هیچ نوشتن توکن در SharedPreferences/فایل/لاگ (تست ایستا + grep در CI)؛ (۲) تست واحد `TokenStore` با fake؛ (۳) تست دستگاه/emulator: ذخیره→kill→خواندن موفق؛ (۴) `clear()` پس از خروج و ۴۰۱ قطعی refresh؛ (۵) رفتار پس از backup/restore و reinstall مستند و آزمون‌شده؛ (۶) `pubspec.lock` پین‌شده.
- **ریسک اگر تأیید نشود:** ورود production ممکن نیست؛ توکن فقط در حافظه (کاربر با هر بستن اپ خارج می‌شود).

## ۳. P-31 — معماری HTTP
### جدول مقایسه
| معیار | **A. ادامهٔ `dart:io` (`HttpClient`)** | **B. `package:http`** | **C. `dio`** |
|---|---|---|---|
| نسخه/تاریخ | SDK؛ بدون بستهٔ جدید | 1.7.0 (صفحه: 2026-12-10؛ صفحهٔ cache تاریخ را با `advisoriesUpdated` ناهم‌خوان نشان داد)؛ 1.6.0 (2025-11-10)؛ 1.5.0 (2025-08-07) | 5.11.1 (2026-09-04) |
| منبع رسمی | api.dart.dev (`dart:io`) | pub.dev/packages/http؛ github.com/dart-lang/http | pub.dev/packages/dio؛ github.com/cfug/dio |
| مجوز | BSD (Dart SDK) | BSD-3-Clause (Dart project authors) | MIT |
| وابستگی‌ها | ندارد | `web`، `meta`، `async`، `http_parser` | `meta`، `mime`، `path`، `async`، `collection`، `http_parser`، `dio_web_adapter` |
| timeout | دست‌ساز (فعلی: deadline متصل به abort) | `Future.timeout` یا تنظیم `HttpClient` زیرین | `sendTimeout`، `receiveTimeout` (نه کل مدت دانلود)، `transformTimeout`؛ `connectTimeout` در مثال‌ها، تعریف صریح در صفحه نیامده |
| cancellation / abort واقعی | دست‌ساز (فعلی: `AbortSignal`→`HttpClientRequest.abort()`، تست‌شده در CI) | از 1.5.0 «پشتیبانی از لغو درخواست پیش از تکمیل» (changelog)؛ نام API در صفحه نیامده | `CancelToken` (یک توکن برای چند درخواست) |
| TLS / pinning | `SecurityContext`/`badCertificateCallback` مستقیم | از طریق Client زیرین | `IOHttpClientAdapter.createHttpClient` + `validateCertificate` (نمونه با SHA-256) |
| Interceptor/refresh | دست‌ساز (فعلی: single-flight refresh) | ندارد؛ `BaseClient` سفارشی | `Interceptor`/`QueuedInterceptor` |
| Retry | دست‌ساز (فعلی: فقط GET یک‌بار) | ندارد (بسته‌ای جدا) | در صفحه ذکر نشده |
| تست‌پذیری | `Transport` تزریقی (۱۷ مورد `test(` در `mobile/test/api_client_test.dart` روی #20 `003c2f4`) | `MockClient` داخلی | adapter سفارشی/mockito |
| ریسک | هزینهٔ نگهداری HTTP خودی؛ پوشش ضعیف وب | اضافه‌شدن چند وابستگی؛ بازنویسی تست‌ها | سطح API بزرگ؛ وابستگی بیشتر؛ برخی رفتارها باید با تست‌های ما بازتولید شوند |

### وضعیت: **باز و تأییدنشده** — دو گزینهٔ باز؛ توصیهٔ فعلی **(الف) ادامهٔ `dart:io`**
- **(الف) ادامهٔ `dart:io`** — توصیهٔ فعلی. **(ب) بستهٔ HTTP** (`http` ≥1.5 یا `dio`).
- **تعارض ثبت‌شده در `DECISIONS.md`:** ردیف اولیهٔ P-31 `dio` را پیشنهاد می‌داد؛ این با توصیهٔ این گزارش تفاوت دارد؛ ردیف در PR #20 به «دو گزینهٔ باز + توصیهٔ فعلی (الف) و علت» بازنویسی شد؛ هیچ تغییر HTTP/بسته‌ای اعمال نشده و تبدیل به `dio`/بستهٔ دیگر بدون تصمیم مالک ممنوع است.
متن توصیه:
دلیل: نیازهای M2.7 (timeout، abort واقعی، refresh single-flight، dedupe GET، retry فقط‌-GET) **همین حالا پیاده و در CI تست‌شده** است؛ هدف‌های MVP موبایل (Android/iOS) هستند و وب هدف نیست؛ افزودن بسته بدون نیاز، سطح وابستگی/اثر زنجیرهٔ تأمین را بالا می‌برد. اگر مالک بخواهد، **B (`http` ≥1.5)** کم‌هزینه‌ترین مهاجرت است و **C** وقتی که interceptor/ابزار غنی‌تر لازم شد.
- **نیازمند تأیید مالک:** فقط اگر بسته جایگزین شود؛ ادامهٔ `dart:io` تأیید جدید نمی‌خواهد.
- **معیار پذیرش:** پس از هر انتخاب، همان ۱۷ مورد `test(` در `api_client_test` (شمارش روی #20 `003c2f4`؛ عدد قبلی ۱۵ نادرست بود) (dedupe با جداسازی نشست، لغو واقعی، timeout/outcomeUnknown، single-flight refresh، بدون retry برای POST) بدون تضعیف عبور کنند؛ تست TLS invalid-certificate اضافه شود.
- **ریسک اگر بسته‌ای انتخاب نشود:** رفتار TLS/پراکسی را باید خودمان تست کنیم؛ پیشنهاد: تست رد گواهی نامعتبر در CI.

## ۴. چک‌لیست موانع (مستقل از P-30/P-31؛ هیچ‌کدام انجام‌شده اعلام نمی‌شود)
| # | مانع | وضعیت فعلی | ریسک / اثر | گزینه‌ها و پیشنهاد | تأیید مالک | معیار پذیرش |
|---|---|---|---|---|---|---|
| 1 | **`pubspec.lock` و pin نسخه‌ها** | **جاری:** غایب در #20/#22/#23؛ **موجود در #24** (`mobile/pubspec.lock` با `flutter pub get` واقعی در CI، SHA-256 تطبیق‌داده‌شده، گزارش #24 §۳‑پ). [تاریخی در زمان نگارش: غایب؛ CI هر بار resolve می‌کرد] | نسخهٔ متغیر ⇒ build غیرقابل‌تکرار؛ ریسک تأمین | کامیت lock تولیدشده در CI/Runner؛ شمردن resolve واقعی | lock فقط resolve بستگی‌های **موجود** است ⇒ قابل‌انجام بدون تأیید بستهٔ جدید؛ تأیید تغییر constraintها با مالک | `flutter pub get --enforce-lockfile` در CI موفق؛ diff lock فقط شامل بسته‌های فعلی |
| 2 | **`intl: any`** | بدون pin | resolve ناپایدار | pin به نسخه‌ای که `flutter_localizations` تحمیل می‌کند (از lock خوانده شود) | مالک (تغییر constraint) | `pubspec` با constraint معین؛ `gen-l10n` + تست‌ها سبز |
| 3 | **`flutter_lints ^6.0.0`** | بدون تأیید مستقل | ابزار dev؛ ریسک کم، ولی خارج از لیست مصوب | تأیید رسمی در DECISIONS یا حذف و استفاده از `flutter_lints` پیش‌فرض الگو | مالک | ردیف تصمیم در DECISIONS؛ `flutter analyze` بدون مشکل |
| 4 | **Golden baseline** | یک تست skip | ریسک رگرسیون RTL | تولید baseline در همان runner CI (نه محلی) برای ثبات رندر؛ commit تصویر | قابل‌انجام بدون تأیید پس از تصمیم CI (artifact یا commit)؛ workflow تغییر نمی‌کند مگر مالک بگوید | تست golden بدون skip و سبز روی runner؛ diff تصویر قابل‌بازبینی |
| 5 | **ماندگاری انتخاب زبان** | فقط در حافظه | ریسک UX؛ مغایر P-16 (انتخاب ذخیره‌شده) | نیازمند ذخیره‌ساز غیرحساس (بستهٔ جدید یا ذخیره‌ساز P-30)؛ یا صرفاً سرور (`PATCH /me`) | مالک (بسته جدید) | بستن/باز کردن اپ ⇒ همان زبان؛ تست widget |
| 6 | **`PATCH /me` locale** | فراخوانی نمی‌شود | عدم همگامی با سرور | اتصال بعد از ورود؛ بدون retry خودکار؛ پیام از `error.code` | قابل‌انجام بدون تأیید (قرارداد موجود) | تست با transport ساختگی: ارسال یک‌بار، خطا ⇒ بدون crash |
| 7 | **PERF-27 روی دستگاه واقعی/شبکهٔ کند** | اجرا نشده | ادعای عملکرد بدون اندازه‌گیری | `flutter run --profile` روی دستگاه مرجع؛ cold-start + jank با DevTools؛ شبیه‌سازی شبکهٔ کند؛ ۳ اجرا، میانه | نیازمند دستگاه/مالک؛ هدف عددی با مالک | گزارش اعداد با نسخهٔ دستگاه/Flutter؛ بدون هدف عددی تا تصمیم مالک |
| 8 | **پوشش تست** | [تاریخی] ۲۰ تست واحد/ویجت؛ جاری: ۳۳ روی #20/#22 `84a396c`، ۴۳ + ۱ skip روی #24 `3eae23d` | بدون تست TLS، ورود واقعی، refresh روی ۴۰۱ سراسری، profile save، ۴۰۳ `account_restricted` | افزودن تست‌ها؛ گزارش coverage (`flutter test --coverage`) | قابل‌انجام بدون تأیید | coverage گزارش‌شده؛ مسیرهای بالا پوشش داده شود |
| 9 | **P-30 / P-31** | **P-30: Approved مشروط، پیاده‌سازی ناقص** (کد در PR #20؛ scaffold بومی و lock در #24 پیاده‌سازی شده؛ تست دستگاه/emulator، backup/reinstall و build iOS NOT RUN)؛ **P-31: باز و تأییدنشده** (دو گزینه؛ توصیهٔ فعلی `dart:io`) | بخش ۲ و ۳ | بخش ۲ و ۳ | P-30: فقط شروط باقی‌مانده؛ P-31: مالک | بخش ۲ و ۳ |
| 10 | OQ-CAL / OQ-BRAND / OQ-SMS | باز | — | — | مالک | خارج از دامنه تا تعیین تکلیف |

## ۵. فهرست منابع — جداسازی شواهد زنده از cache
**الف) منابع رسمی که در لحظهٔ بازبینی بدون علامت «stored copy» خوانده شدند (شواهد live‌تر؛ مبنای ادعاهای نسخه/SDK/مجوز):**
- pub.dev API نسخهٔ `flutter_secure_storage 11.2.0`: انتشار 2026-09-16؛ Dart `>=3.8.0 <4.0.0`؛ Flutter `>=3.19.0`؛ بدون retracted/discontinued/advisory.
- pub.dev changelog `flutter_secure_storage`: 11.0.0 (2026-08-06) ⇒ `minSdk 24`، `compileSdk 37`، رفع `encryptedSharedPreferences`/`sharedPreferencesName`؛ 11.1.0 ⇒ `checkUpgradeStatus()`؛ 11.2.0 ⇒ `requireBiometricsPerOperation`.
- pub.dev license page (`flutter_secure_storage`): BSD-3-Clause («Copyright 2017 German Saprykin»).
- شواهد CI زنده: `flutter pub get` در CI نسخهٔ 11.2.0 و تراگذری‌ها را resolve کرد؛ `analyze` و ۳۱ تست موفق (Runهای PR #22؛ snapshot تاریخی — بعداً ۳۳ تست روی #22 `84a396c` و ۴۳ + ۱ skip روی #24 `3eae23d`).

**ب) منابع cache‌شده/نیازمند راستی‌آزمایی مجدد (با `retrieved_at` قدیمی‌تر؛ فقط مبنای کمکی):**
- README صفحهٔ بسته (retrieved 2026-10-27): رمزنگاری Android، backup caveat، accessibility iOS؛ **بخش minSdk آن (23) قدیمی است** و با changelog تعارض دارد.
- github.com/mogol/flutter_secure_storage (retrieved 2026-12-01): BSD-3-Clause؛ غیرآرشیو؛ تعداد issue/PR.
- صفحات `biometric_storage`، `dio`، `http` و licenseها (retrieved 2026-10 تا 2026-12): نسخه‌ها/مجوزها (`biometric_storage` 5.0.1 MIT؛ `dio` 5.11.1 MIT؛ `http` 1.7.0 BSD-3-Clause)؛ تاریخ `http 1.7.0` با `advisoriesUpdated` ناهم‌خوان بود ⇒ قبل از تصمیم P-31 زنده راستی‌آزمایی شود.
- SECURITY.md §8 و `docs/DECISIONS.md` (P-30، P-31، P-32) در همین مخزن.

## ۶. روش امن تولید و commit کردن `pubspec.lock` (بدون تغییر workflow P-32)
> **snapshot تاریخی:** این بخش پیش از #24 نوشته شد. در #24 lock با `flutter pub get` واقعی در CI (Flutter 3.38.5) تولید، با چاپ لاگ بازیابی و SHA-256 تطبیق داده شد (گزارش #24 §۳‑پ)؛ دست‌ساز نیست. روش‌های زیر پیشنهادهای زمان نگارش‌اند.

**هیچ نسخه/constraint جدیدی انتخاب نمی‌شود**؛ lock فقط نتیجهٔ resolve همان `pubspec.yaml` فعلی است. مشکل: workflow تأییدشده فقط‌خواندنی است (بدون artifact/commit) و محیط عامل به pub.dev دسترسی ندارد.

| روش | شرح | نیاز به تغییر/تأیید | ارزیابی |
|---|---|---|---|
| **۱ (توصیه‌شده)** | مالک/توسعه‌دهنده با **Flutter 3.38.5 / Dart 3.10.4** (همان SDK CI) در `mobile/` اجرا کند: `flutter pub get` سپس `git add mobile/pubspec.lock` و commit روی شاخهٔ PR #20 | بدون تغییر workflow؛ نیازمند اجرای دستی مالک | امن‌ترین؛ lock با هش‌های واقعی pub |
| ۲ | یک workflow **جدا و یک‌بار مصرف** (`workflow_dispatch`) فقط برای چاپ/آپلود `pubspec.lock` | **workflow جدید و artifact** (P-32 هر دو را شامل نمی‌شود) ⇒ پیشنهاد جدا و تأیید مالک لازم | فقط پس از تأیید؛ من انجام نمی‌دهم |
| ۳ | ساخت دستی lock از لاگ CI + هش‌های API | — | **رد می‌شود**؛ جعل‌پذیر و شکننده |

**معیار پذیرش:** `mobile/pubspec.lock` کامیت‌شده؛ diff فقط شامل بسته‌های فعلی (از جمله `flutter_secure_storage 11.2.0` و تراگذری‌های ثبت‌شده در §P-30)؛ `flutter pub get --enforce-lockfile` و `analyze/test` در CI سبز؛ هیچ تغییر constraint.

## ۷. طرح کمینهٔ scaffold بومی Android/iOS [snapshot تاریخی — طرح زمان نگارش]
> **وضعیت جاری:** scaffold در PR #24 (`3eae23d`، Draft) پیاده‌سازی شده: خروجی واقعی `flutter create` (در CI)، applicationId/bundle id `ir.hamdanesh.app`، minSdk 24، `allowBackup=false` + قواعد exclude، Keychain `first_unlock_this_device`، CI Android debug/release موفق. **NOT RUN:** build iOS و تست دستگاه/emulator؛ امضای release هنوز با debug-key (غیر production). متن زیر برای سابقه است.

**چرا لازم بود:** شروط P-30 (backup/exclude/minSdk/Keychain) بدون `mobile/android` و `mobile/ios` قابل اعمال و آزمایش نیست.

**روش پیشنهادی:** `flutter create --platforms=android,ios --project-name hamdanesh mobile` با Flutter 3.38.5 (فقط توسط مالک/CI تأییدشده؛ نه دستی). این کار `pubspec.yaml`/`lib` موجود را بازنویسی نمی‌کند ولی فایل‌های زیر را اضافه می‌کند (فهرست از ساختار استاندارد قالب Flutter؛ **نسخهٔ دقیق قالب باید پس از ایجاد بازبینی شود**):
- Android: `mobile/android/` شامل `settings.gradle(.kts)`، `build.gradle(.kts)`، `gradle.properties`، `gradle/wrapper/*`، `app/build.gradle(.kts)`، `app/src/main/AndroidManifest.xml`، `app/src/main/kotlin/.../MainActivity.kt`، منابع (`res/`)، و debug/profile manifest.
- iOS: `mobile/ios/` شامل `Runner.xcodeproj`، `Runner.xcworkspace`، `Runner/AppDelegate.swift`، `Runner/Info.plist`، `Assets.xcassets`، `Flutter/*.xcconfig`.
- تغییرات کمینهٔ دستی پس از ایجاد: `AndroidManifest.xml` ⇒ `android:allowBackup="false"` + قواعد exclude داده‌های افزونه (نام دقیق فایل‌ها طبق README **زندهٔ** نسخهٔ 11.2.0 راستی‌آزمایی شود)؛ `minSdk` ≥ 24 (مبنای سازگاری Flutter 3.38.5 و `flutter_secure_storage 11.2.0`; قالب Flutter و CI باید مقدار نهایی را تأیید کنند)؛ iOS: بدون entitlement اضافه برای Keychain پیش‌فرض (macOS خارج از دامنه).

**تصمیم‌های مالک لازم:** (۱) تأیید ایجاد scaffold؛ (۲) **applicationId / bundle identifier** — [جاری] مقدار `ir.hamdanesh.app` تأیید و تثبیت شد؛ **این تأیید OQ-BRAND را نبست**: نام نمایشی/برند همچنان باز است؛ (۳) نام نمایشی موقت اپ (OQ-BRAND باز)؛ (۴) هر نیاز امضا/signing (فعلاً خارج از دامنه).

**آنچه این scaffold ثابت نمی‌کند:** [تاریخی؛ جاری: #24 build اندروید را در CI انجام می‌دهد، iOS نه] CI زمان نگارش build اندروید/iOS نمی‌کند؛ تست دستگاه (kill/restart، backup/restore، reinstall، قفل) هنوز نیاز به emulator/دستگاه و (احتمالاً) `integration_test` دارد؛ `integration_test` بستهٔ SDK ولی **وابستگی dev جدید** است و جدا نیازمند تأیید مالک است. **هیچ تست دستگاهی انجام یا ادعا نشده است.**
