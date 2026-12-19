# گزارش تصمیم‌محور M2.7 — P-30، P-31 و موانع باقی‌مانده

> **نوع سند:** فقط مستندات و پیشنهاد. هیچ کد، dependency، lockfile، workflow، secret یا سرویس خارجی تغییر نکرده است. هیچ‌یک از پیشنهادهای این سند تأیید نشده است؛ انتخاب نهایی P-30/P-31 با مالک است و تا آن زمان اجرای تغییرات وابسته متوقف می‌ماند. OQ-CAL، OQ-BRAND و OQ-SMS باز هستند. M2.8 و Phase 03 شروع نشده‌اند.

## ۰. SHA مبنا (2026-12-19)
| مورد | مقدار |
|---|---|
| `main` | `c3607694a086beb3556aead8abf31a2492b541c2` |
| PR #20 (Draft) | `c445d745101772fd6729b89697a6582a8a1b6309`؛ CI عمومی: push `50494168481`، pull_request `50494172515` ✅ |
| PR #22 (Draft؛ base = شاخهٔ PR #20) | `3ae5149c3eb4f54e8a8813fd5f7a79ad70d1b932`؛ Flutter push `50494177383`، pull_request `50494180448` ✅؛ CI عمومی `50494180430` ✅ |
| PR #21 (Draft) | `f979cae` (همگام‌سازی `NEXT.md`) |
| PR #4 | `9183669b75ffc10c6854e3e9e93fac5f25d6a0f5` — دست‌نخورده |
| Flutter در CI | 3.38.5 (SHA SDK `f6ff1529fd6d8af5f706051d9251ac9231c83407`)، Dart 3.10.4 |
| وضعیت تست‌ها | `analyze`: بدون مشکل؛ `test`: ۲۰ موفق + ۱ skip (golden). تفکیک: `api_client_test` ۱۵، `login_widget_test` ۴، `locale_test` ۱؛ `golden_login_test` skip |
| pubspec (شاخهٔ M2.7) | `sdk: ^3.9.0`؛ `flutter_riverpod: ^3.0.0` (P-01)؛ `intl: any`؛ dev: `flutter_lints: ^6.0.0`؛ بدون `pubspec.lock` |

## ۱. محدودیت روش و کیفیت منابع (صادقانه)
- محیط عامل به `pub.dev` و `storage.googleapis.com` دسترسی مستقیم ندارد؛ اطلاعات بسته‌ها از طریق ابزار خواندن صفحه (WebFetch) از **نسخهٔ ذخیره‌شدهٔ (cache) صفحات pub.dev/GitHub** گرفته شد و تاریخ بازیابی هر صفحه 2026-10 تا 2026-12 است. چند صفحه کوتاه‌شده بود. پیش از تصمیم نهایی باید **مالک یا CI** نسخه/مجوز/تاریخ را روی منبع زنده تأیید کند.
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
| Android | Keystore: کلید پوشش‌دهنده RSA-OAEP(SHA-256) + رمز AES-GCM؛ minSdk 23؛ `EncryptedSharedPreferences` «دیگر توصیه نمی‌شود» | Keystore با الزام بیومتریک (اجباری‌شدن احراز تعاملی برای هر خواندن) | قابل‌پیاده‌سازی |
| مناسب refresh token بدون دخالت کاربر | **بله** | **خیر/نامناسب** (هر دسترسی ممکن است prompt بیومتریک بخواهد؛ بازیابی نشست در پس‌زمینه شکسته می‌شود) | بله |
| تست‌پذیری | interface تعویض‌پذیر (`TokenStore`)؛ بسته mock دارد (mocktail در dev-deps) | مشابه | کامل ولی هزینهٔ زیاد |
| نگهداری/وضعیت | فعال (چند انتشار در 2026-09)؛ مخزن غیرآرشیو؛ 13 issue و 16 PR باز (نمونهٔ cache) | آخرین پایدار 2024؛ فقط dev-release جدید | بار نگهداری روی ما |
| ریسک‌های شناخته‌شده | Backup اندروید می‌تواند `InvalidKeyException: Failed to unwrap key` بسازد؛ نیازمند `allowBackup=false`/exclude؛ وب «تجربی»؛ مهاجرت اجباری v9→v10؛ ماندگاری پس از reinstall «بیان نشده» | وابستگی `ffi`/`win32`، پایدار قدیمی | ریسک رمزنگاری خودساخته؛ بالاترین ریسک امنیتی |

### پیشنهاد (تأییدنشده): گزینهٔ A
`flutter_secure_storage` با لایهٔ `TokenStore` فعلی به‌عنوان تنها نقطهٔ ورود؛ پیکربندی پیشنهادی: iOS `first_unlock_this_device` (بدون انتقال به دستگاه دیگر، دسترسی پس از اولین باز شدن قفل برای refresh در پس‌زمینه)، Android: `allowBackup=false` و exclude فایل‌های افزونه، `minSdk ≥ 23`.
- **نیازمند تأیید مالک:** بله (بسته و نسخه).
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
| تست‌پذیری | `Transport` تزریقی (۱۵ تست فعلی) | `MockClient` داخلی | adapter سفارشی/mockito |
| ریسک | هزینهٔ نگهداری HTTP خودی؛ پوشش ضعیف وب | اضافه‌شدن چند وابستگی؛ بازنویسی تست‌ها | سطح API بزرگ؛ وابستگی بیشتر؛ برخی رفتارها باید با تست‌های ما بازتولید شوند |

### پیشنهاد (تأییدنشده): **ادامهٔ A (`dart:io`) در M2.7** و بازنگری در Phase بعد
دلیل: نیازهای M2.7 (timeout، abort واقعی، refresh single-flight، dedupe GET، retry فقط‌-GET) **همین حالا پیاده و در CI تست‌شده** است؛ هدف‌های MVP موبایل (Android/iOS) هستند و وب هدف نیست؛ افزودن بسته بدون نیاز، سطح وابستگی/اثر زنجیرهٔ تأمین را بالا می‌برد. اگر مالک بخواهد، **B (`http` ≥1.5)** کم‌هزینه‌ترین مهاجرت است و **C** وقتی که interceptor/ابزار غنی‌تر لازم شد.
- **نیازمند تأیید مالک:** فقط اگر بسته جایگزین شود؛ ادامهٔ `dart:io` تأیید جدید نمی‌خواهد.
- **معیار پذیرش:** پس از هر انتخاب، همان ۱۵ تست `api_client_test` (dedupe با جداسازی نشست، لغو واقعی، timeout/outcomeUnknown، single-flight refresh، بدون retry برای POST) بدون تضعیف عبور کنند؛ تست TLS invalid-certificate اضافه شود.
- **ریسک اگر بسته‌ای انتخاب نشود:** رفتار TLS/پراکسی را باید خودمان تست کنیم؛ پیشنهاد: تست رد گواهی نامعتبر در CI.

## ۴. چک‌لیست موانع (مستقل از P-30/P-31؛ هیچ‌کدام انجام‌شده اعلام نمی‌شود)
| # | مانع | وضعیت فعلی | ریسک / اثر | گزینه‌ها و پیشنهاد | تأیید مالک | معیار پذیرش |
|---|---|---|---|---|---|---|
| 1 | **`pubspec.lock` و pin نسخه‌ها** | غایب؛ CI هر بار resolve می‌کند | نسخهٔ متغیر ⇒ build غیرقابل‌تکرار؛ ریسک تأمین | کامیت lock تولیدشده در CI/Runner؛ شمردن resolve واقعی | lock فقط resolve بستگی‌های **موجود** است ⇒ قابل‌انجام بدون تأیید بستهٔ جدید؛ تأیید تغییر constraintها با مالک | `flutter pub get --enforce-lockfile` در CI موفق؛ diff lock فقط شامل بسته‌های فعلی |
| 2 | **`intl: any`** | بدون pin | resolve ناپایدار | pin به نسخه‌ای که `flutter_localizations` تحمیل می‌کند (از lock خوانده شود) | مالک (تغییر constraint) | `pubspec` با constraint معین؛ `gen-l10n` + تست‌ها سبز |
| 3 | **`flutter_lints ^6.0.0`** | بدون تأیید مستقل | ابزار dev؛ ریسک کم، ولی خارج از لیست مصوب | تأیید رسمی در DECISIONS یا حذف و استفاده از `flutter_lints` پیش‌فرض الگو | مالک | ردیف تصمیم در DECISIONS؛ `flutter analyze` بدون مشکل |
| 4 | **Golden baseline** | یک تست skip | ریسک رگرسیون RTL | تولید baseline در همان runner CI (نه محلی) برای ثبات رندر؛ commit تصویر | قابل‌انجام بدون تأیید پس از تصمیم CI (artifact یا commit)؛ workflow تغییر نمی‌کند مگر مالک بگوید | تست golden بدون skip و سبز روی runner؛ diff تصویر قابل‌بازبینی |
| 5 | **ماندگاری انتخاب زبان** | فقط در حافظه | ریسک UX؛ مغایر P-16 (انتخاب ذخیره‌شده) | نیازمند ذخیره‌ساز غیرحساس (بستهٔ جدید یا ذخیره‌ساز P-30)؛ یا صرفاً سرور (`PATCH /me`) | مالک (بسته جدید) | بستن/باز کردن اپ ⇒ همان زبان؛ تست widget |
| 6 | **`PATCH /me` locale** | فراخوانی نمی‌شود | عدم همگامی با سرور | اتصال بعد از ورود؛ بدون retry خودکار؛ پیام از `error.code` | قابل‌انجام بدون تأیید (قرارداد موجود) | تست با transport ساختگی: ارسال یک‌بار، خطا ⇒ بدون crash |
| 7 | **PERF-27 روی دستگاه واقعی/شبکهٔ کند** | اجرا نشده | ادعای عملکرد بدون اندازه‌گیری | `flutter run --profile` روی دستگاه مرجع؛ cold-start + jank با DevTools؛ شبیه‌سازی شبکهٔ کند؛ ۳ اجرا، میانه | نیازمند دستگاه/مالک؛ هدف عددی با مالک | گزارش اعداد با نسخهٔ دستگاه/Flutter؛ بدون هدف عددی تا تصمیم مالک |
| 8 | **پوشش تست** | ۲۰ تست واحد/ویجت | بدون تست TLS، ورود واقعی، refresh روی ۴۰۱ سراسری، profile save، ۴۰۳ `account_restricted` | افزودن تست‌ها؛ گزارش coverage (`flutter test --coverage`) | قابل‌انجام بدون تأیید | coverage گزارش‌شده؛ مسیرهای بالا پوشش داده شود |
| 9 | **P-30 / P-31** | تأییدنشده | بخش ۲ و ۳ | بخش ۲ و ۳ | مالک | بخش ۲ و ۳ |
| 10 | OQ-CAL / OQ-BRAND / OQ-SMS | باز | — | — | مالک | خارج از دامنه تا تعیین تکلیف |

## ۵. فهرست منابع (برای راستی‌آزمایی توسط مالک/CI)
- pub.dev/packages/flutter_secure_storage — 11.2.0 (2026-09-16)؛ license: BSD-3-Clause؛ README (Android Keystore RSA-OAEP + AES-GCM، minSdk 23، backup caveat، iOS accessibility)
- github.com/mogol/flutter_secure_storage — BSD-3-Clause؛ غیرآرشیو (نمونهٔ cache 2026-12-01)
- pub.dev/packages/biometric_storage — 5.0.1 (2024-02-03)؛ MIT؛ 6.0.0-dev.\* پیش‌انتشار
- pub.dev/packages/dio — 5.11.1 (2026-09-04)؛ MIT؛ README (CancelToken، timeouts، `IOHttpClientAdapter`/`validateCertificate`، interceptors)
- pub.dev/packages/http — 1.7.0؛ BSD-3-Clause؛ changelog: لغو درخواست از 1.5.0
- SECURITY.md §8 و `docs/DECISIONS.md` (P-30، P-31، P-32) در همین مخزن.
