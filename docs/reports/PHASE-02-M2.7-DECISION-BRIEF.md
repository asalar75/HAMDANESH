# گزارش تصمیم‌یار — M2.7 (اسکلت Flutter): P-01 و P-16

> **وضعیت (به‌روز 2026-12-16): P-01 و P-16 با کامنت صریح مالک روی Issue #18 (2026-12-16T16:31:38Z) Approved شده و در `docs/DECISIONS.md` («مصوبات مالک — 2026-12-16») ثبت شده‌اند.** این گزارش اکنون سندی تاریخی/مستندکنندهٔ شواهد و گزینه‌هاست؛ متن §3 و §4 «پیشنهاد» پیش از تصمیم بود و در تعارض، `DECISIONS.md` مرجع است. مصوبه: Riverpod 3.x بدون codegen؛ زبان‌های MVP فارسی (پیش‌فرض) + انگلیسی؛ ARB+`gen_l10n`؛ gettext/`.po`/`LocaleMiddleware` در Backend؛ تقدم locale: انتخاب ذخیره‌شدهٔ کاربر > زبان دستگاه > `fa`؛ رقم‌ها locale-aware؛ شمسی خارج از دامنه تا OQ-CAL. OQ-CAL، OQ-BRAND، OQ-SMS و هر تصمیم دیگر **باز** می‌مانند. مبنای تاریخی: `main` = `cd72e34763891e6f82f2e5ddcc59867047b8f759`؛ منبع دستور: Issue #18. تاریخ نگارش اولیه: 2026-12-16.

## 1. شواهد از مخزن (main)

| منبع | یافته |
|---|---|
| `docs/DECISIONS.md` §2 | P-01 = Riverpod (جایگزین‌ها: Bloc، Provider؛ فاز 02)؛ P-16 = `Accept-Language` + ترجمه با کلید و `.po` در بک‌اند + ARB در Flutter (جایگزین: JSON سفارشی). هر دو «پیشنهادی». OQ-CAL (کتابخانهٔ تقویم شمسی) و OQ-BRAND (فونت فارسی/مجوز) باز. |
| `docs/ROADMAP.md` Phase 02 | M2.7 = «اسکلت Flutter (RTL، تم، login)». معیار پذیرش Phase 02 شامل AC-01 و AC-09. |
| `docs/ARCHITECTURE.md` §5 | ساختار `mobile/lib/{app,core,features,l10n}` با لایه‌های `data/domain/presentation` «پیشنهادی»؛ state management «انتخاب در Phase 01 (پیشنهاد Riverpod)»؛ توکن‌ها در `flutter_secure_storage`؛ نمایش شمسی با کتابخانهٔ جلالی؛ API همیشه UTC. |
| `docs/API.md` §1 | `Accept-Language: fa` (پیش‌فرض) / `en` برای پیام خطا و کاتالوگ؛ `error.code` پایدار و مستقل از زبان، `message` محلی‌سازی می‌شود؛ زمان‌ها UTC ISO-8601. |
| `docs/SECURITY.md` §8 | Keychain/Keystore، عدم ثبت داده حساس در لاگ، pinning و obfuscation در فاز انتشار. |
| `docs/TESTING.md` | `flutter test`/`integration_test`، golden فارسی/RTL، داده فارسی واقع‌گرایانه، تست تبدیل UTC⇄شمسی (کتابخانه پس از OQ-CAL). |
| `docs/SRS.md` | NFR-I18N-01: همهٔ متن‌ها از کاتالوگ ترجمه، RTL، آمادگی چندزبانه (نمایش شمسی در SRS اکنون مشروط به OQ-CAL است؛ در زمان نگارش اولیه الزامی بود)؛ AC-07 (فقط UTC در API)، AC-10. |
| وضعیت کد | پوشهٔ `mobile/` وجود ندارد؛ هیچ ادعای سازگاری با کد Flutter موجود مطرح نمی‌شود. |
| Backend واقعی (M2.6) | `LANGUAGE_CODE="fa"`، `USE_I18N=True`؛ ستون `identity_users.locale` (پیش‌فرض `fa`) و `GET/PATCH /me` فیلد `locale` (regex `^[a-z]{2}(-[A-Z]{2})?$`) و `timezone` را دارند. |

### 1.1 ناسازگاری‌های مستندات با کد (مهم برای P-16)
1. **`Accept-Language` در Backend پیاده نشده است.** در `MIDDLEWARE` (`config/settings/base.py`) فقط `RequestIDMiddleware`، `SecurityMiddleware` و `CommonMiddleware` هست؛ `LocaleMiddleware`، `LANGUAGES` و `LOCALE_PATHS` تنظیم نشده و پوشهٔ `backend/locale/` وجود ندارد. در Django 5.2 (نسخهٔ نصب‌شده 5.2.20؛ خواندن `django/middleware/locale.py` و `trans_real.py`) تشخیص زبان از `Accept-Language` فقط با `LocaleMiddleware` فعال می‌شود.
2. **پیام‌های خطای API متن فارسی ثابت در کدند** (مثلاً `ApiError("payload_too_large", "حجم درخواست …")`، پیام‌های serializer)، نه کلید ترجمه؛ پس رفتار `en` مستند‌شده در API.md §1 هنوز وجود ندارد. `error.code` پایدار است و برای کلاینت کافی است.
3. **منبع حقیقت locale مشخص نیست:** هم هدر `Accept-Language` و هم `users.locale` وجود دارد؛ تقدم آن‌ها در هیچ سندی تعریف نشده.
4. `API.md` فقط `fa`/`en` را نام می‌برد؛ قاعدهٔ تطبیق `fa-IR`/`en-US` و زبان پشتیبانی‌نشده تعریف نشده است.

## 2. منابع بیرونی (فقط منابع رسمی؛ تاریخ بازیابی)

| منبع | یافته | تاریخ بازیابی / محدودیت |
|---|---|---|
| pub.dev — `flutter_riverpod` (API رسمی بسته) | آخرین پایدار **3.5.0** منتشرشده 2026-11-06؛ SDK: Dart `^3.12.0`، Flutter `>=3.0.0`؛ نسخه‌های قبلی 3.2.1 (2026-02-03)، 3.2.0 (2026-01-17)، 3.1.0 (2025-12-26)، 3.0.3 (2025-10-09) | 2026-12-15 (نسخهٔ ذخیره‌شدهٔ ابزار fetch). فهرست کوتاه‌شده بود؛ نسخهٔ 3.3/3.4 تاریخ کامل نداشت |
| pub.dev — `flutter_bloc` | آخرین پایدار **9.1.3** (تاریخ نسبی «8 days ago» ≈ 2026-12-08؛ تاریخ مطلق در یکی از دو fetch 2026-12-07 گزارش شد)؛ SDK: Dart `^3.14.0`؛ 9.1.2 «20 days ago»؛ 9.1.1 «19 months ago»؛ 9.1.0 «21 months ago» | 2026-12-16. **تاریخ‌ها نسبی/ناقص‌اند؛ پیش از اجرا مستقیماً روی pub.dev بازبینی شود** |
| Flutter releases JSON (`storage.googleapis.com/flutter_infra_release`) | پایدار فعلی **Flutter 3.50.3** (2026-12-10، Dart 3.14.3)؛ قبلی‌ها 3.50.2 (2026-12-05، Dart 3.14.2)، 3.50.1 (2026-11-20، Dart 3.14.0) | 2026-12-15 (فهرست کوتاه‌شده) |
| docs.flutter.dev — Internationalizing Flutter apps | gen_l10n با `l10n.yaml` + ARB؛ `flutter_localizations` + `intl`؛ `GlobalWidgetsLocalizations.delegate` جهت RTL/LTR را تعیین می‌کند؛ plural/select و `NumberFormat`/`DateFormat` از `intl`؛ حل locale: تطبیق دقیق، سپس اولین `languageCode` مشابه، سپس اولین locale در `supportedLocales`؛ `localeResolutionCallback` قابل‌override. صفحه خود را «Flutter 3.50، آخرین به‌روزرسانی 2026-12-10» معرفی می‌کند. **نکتهٔ مهم:** در Flutter 3.50 پروژه‌های جدید از بستهٔ `material_ui` استفاده می‌کنند، `GlobalMaterialLocalizations` در `flutter_localizations` منسوخ/تکراری است (خطر `ambiguous_import`)، و `AppLocalizations.localizationsDelegates` با `material_ui` به Flutter ≥ 3.50.2 نیاز دارد | 2026-12-15 (نسخهٔ ذخیره‌شده) |
| Django 5.2 `LocaleMiddleware` | **از کد نصب‌شدهٔ مخزن (5.2.20) خوانده شد**، نه از مستندات آنلاین (fetch مستندات Django به‌دلیل محدودیت ابزار انجام نشد). `LocaleMiddleware.process_request` زبان را با `get_language_from_request` فعال می‌کند؛ `get_supported_language_variant` واریانت عمومی را انتخاب می‌کند و طول کد را محدود می‌کند (ضد DoS)؛ `conf/locale` دارای `fa` و `en` است | 2026-12-16 |

**قید:** هیچ بسته‌ای در این مرحله نصب یا قفل نمی‌شود. اعداد نسخه فقط شواهد تصمیم‌اند و در prompt اجرایی باید دوباره از منبع رسمی و با lockfile/`pubspec.lock` پین شوند. چون Flutter 3.50 تغییر ساختاری `material_ui` را دارد، نسخهٔ دقیق Flutter و الگوی import باید در ابتدای M2.7 با مستندات همان زمان بازبینی شود.

## 3. P-01 — مقایسهٔ مدیریت state: Riverpod / Bloc / Provider

> **وضعیت جاری (مرجع: `DECISIONS.md` و §7): P-01 Approved (2026-12-16) — Riverpod 3.x، بدون code generation؛ `Provider`/`AsyncNotifier` و Repository جدا؛ Bloc و Provider انتخاب نمی‌شوند.** مقایسه و «پیشنهاد» زیر **تاریخی و مربوط به پیش از مصوبهٔ 2026-12-16** است و برای ثبت شواهد تصمیم نگه داشته شده؛ در تعارض، `DECISIONS.md` و §7 معتبرند.

| معیار | Riverpod (3.x) | Bloc (flutter_bloc 9.x) | Provider |
|---|---|---|---|
| پیچیدگی | کم تا متوسط؛ providerها تعریف‌شده در سطح فایل و compile-safe؛ کد‌ژن اختیاری | متوسط تا زیاد؛ Event/State/Bloc برای هر فیچر (boilerplate بیشتر) | کم، اما کنترل وابستگی/زمان‌بندی ضعیف‌تر در مقیاس |
| تست‌پذیری | override مستقیم provider در `ProviderContainer`؛ بدون وابستگی به widget tree | `bloc_test`؛ تست رویداد→حالت صریح و قابل‌پیش‌بینی | قابل‌قبول، ولی وابسته به `BuildContext` |
| مدیریت async | `FutureProvider`/`AsyncNotifier` و `AsyncValue` (loading/error/data) داخلی | `Stream`/`emit` در Bloc؛ بسیار صریح؛ هندلینگ async دستی‌تر | دستی (`ChangeNotifier` + فلگ‌ها) |
| نگهداری/مقیاس | مناسب فیچرمحور؛ وابستگی‌ها explicit | الگوی استاندارد تیمی؛ جدایی بسیار شفاف UI/منطق | برای اپ بزرگ پرمخاطره |
| منحنی یادگیری | متوسط (مفاهیم ref/provider/notifier) | متوسط تا بالا (مفهوم event/state) | پایین |
| اکوسیستم | رایج؛ همان نویسنده‌ی Provider؛ نسخهٔ 3.x فعال (آخرین 2026-11-06) | رایج و فعال (آخرین 9.1.3؛ Dart ≥ 3.14) | قدیمی‌تر؛ جایگزین نویسنده‌اش Riverpod است (ادعای «منسوخ» بدون منبع نوشته نمی‌شود) |
| تناسب با `features/*/{data,domain,presentation}` | بسیار خوب: repository را provider می‌کند و `presentation` به notifier وصل می‌شود | خوب: Bloc در `presentation`، repository تزریق‌شده | متوسط |
| نیاز Dart/Flutter | Dart ≥ 3.12 | Dart ≥ 3.14 (با Flutter 3.50.x سازگار از نظر عدد؛ بررسی عملی لازم) | — |

**ریسک‌ها:** Riverpod: مهاجرت 2→3 ناسازگاری‌هایی دارد (پروژه جدید است، پس مهاجرت لازم نیست)؛ ممکن است تیم با مفاهیمش آشنا نباشد. Bloc: boilerplate و حجم کد بالاتر برای اسکلت اولیه. Provider: فقط در صورت توجیه واقعی (اپ بسیار کوچک)؛ برای MVP با 10 فیچر توجیهی یافت نشد.

**پیشنهاد فنی Claude (تاریخی؛ پیش از مصوبه — بعداً با همین محتوا توسط مالک Approved شد، نک. بالای §3):** Riverpod (همان پیشنهاد P-01) با `flutter_riverpod` 3.x و `AsyncNotifier` برای فیچر‌ها؛ در ابتدا بدون code-generation (کاهش وابستگی/خطای build). دلیل: تست‌پذیری ساده، async داخلی، boilerplate کمتر برای اسکلت، تناسب با ساختار feature-first. **جایگزین قابل‌قبول:** Bloc اگر تیم/مالک ترجیح الگوی رویدادمحور و قراردادهای سخت‌گیرانهٔ تیمی دارد. (ارزیابی شواهد ثانوی مانند تجربهٔ تیم — OQ-04 — در زمان نگارش باز بود و جایگزین مصوبهٔ مالک نمی‌شود.)

## 4. P-16 — قرارداد زبان end-to-end

> **وضعیت جاری (مرجع: `DECISIONS.md` و §7): P-16 Approved (2026-12-16).** زبان‌های MVP: `fa` (پیش‌فرض) + `en`. Flutter: ARB + `gen_l10n`. Backend: Django gettext + `.po` + `LocaleMiddleware` (**مصوب؛ اما اجرای Backend جدا و تحت D4 زمان‌بندی می‌شود؛ هیچ تاریخ یا PR اجرایی اعلام نشده**). تقدم locale = انتخاب ذخیره‌شدهٔ کاربر > زبان دستگاه (فقط در نبود انتخاب کاربر) > `fa`؛ اپ `Accept-Language` را مطابق locale مؤثر می‌فرستد؛ زبان نامعتبر/پشتیبانی‌نشده ⇒ fallback `fa`؛ API زمان را UTC نگه می‌دارد؛ رقم‌ها locale-aware (فارسی در `fa`، لاتین در `en`)؛ شمسی خارج از دامنه تا OQ-CAL؛ پیام‌های اپ از ARB و بر پایهٔ `error.code` با `message` سرور به‌عنوان fallback. تا اجرای Backend، اپ بر `error.code` + ARB تکیه می‌کند و رفتار `en` سرور ادعا نمی‌شود. **متن §4.1–§4.3 زیر در اصل پیشنهاد پیش از مصوبه بود؛ بندهایی که با این وضعیت تعارض داشتند اصلاح یا تاریخی برچسب شده‌اند؛ در تعارض، `DECISIONS.md` و §7 معتبرند.**

### 4.1 وضعیت و شکاف‌ها
بخش 1.1 همین گزارش: شکاف بین مستندات (`Accept-Language`) و کد (بدون `LocaleMiddleware`، پیام ثابت فارسی). برای Flutter قرارداد ARB + `gen_l10n` در منبع رسمی تأیید شد (§2).

### 4.2 قرارداد P-16 (متن اصلی پیشنهاد پیش از مصوبه؛ بندها با وضعیت مصوب همگام شدند)
1. **زبان‌ها (مصوب):** پیش‌فرض `fa` (RTL) و `en` در MVP. زبان دیگری بدون تصمیم جدا مالک اضافه نمی‌شود.
2. **منبع حقیقت locale (مصوب):** (الف) انتخاب صریح کاربر در اپ، که با `PATCH /me {locale}` در سرور ذخیره می‌شود؛ (ب) اگر کاربر انتخاب نکرده باشد: locale دستگاه پس از تطبیق با زبان‌های پشتیبانی‌شده؛ (ج) در نهایت `fa`. اپ در هر درخواست `Accept-Language` را با locale مؤثر می‌فرستد؛ سرور برای کاربر احرازشده به هدر ترجیح می‌دهد (چون اپ هدر را از همان منبع می‌سازد، تعارض پیش نمی‌آید). *(در پیشنهاد اولیه فقط پیشنهاد بود؛ اکنون مصوب P-16 است.)*
3. **Backend:** افزودن `LocaleMiddleware` (پس از `SessionMiddleware`-معادل؛ در این پروژه بدون session، بعد از `RequestIDMiddleware`/`SecurityMiddleware` و پیش از `CommonMiddleware`)، `LANGUAGES=[("fa",…),("en",…)]`، `LOCALE_PATHS`، پیام‌ها با `gettext_lazy` و فایل‌های `.po`. `error.code` ثابت می‌ماند. هدر پاسخ `Content-Language` و `Vary: Accept-Language` (Django `LocaleMiddleware` همین را اضافه می‌کند). زبان ناشناخته ⇒ fallback `fa` بدون خطا. *این کار در Backend فعلی انجام نشده، **مصوب است ولی اجرای آن تغییر جداگانهٔ Backend است** و زمان‌بندی آن (D4) هنوز تعیین نشده؛ بخشی از اسکلت Flutter نیست.*
4. **Flutter:** `l10n.yaml` + `lib/l10n/app_fa.arb` (قالب) و `app_en.arb`؛ `supportedLocales=[fa, en]`؛ `GlobalWidgetsLocalizations` برای RTL؛ فونت و تم پس از OQ-BRAND. مراقب تغییر Flutter 3.50 در `material_ui` (§2).
5. **اعداد/تاریخ:** API همیشه UTC ISO-8601؛ تبدیل به شمسی فقط در کلاینت (کتابخانه پس از OQ-CAL، حل‌نشده). پشتیبانی `intl` از تقویم جلالی محدود/نامشخص است و بدون شواهد قطعی ادعا نمی‌شود؛ تبدیل شمسی نیازمند بستهٔ جدا و تصمیم OQ-CAL است. رقم‌ها (مصوب): locale-aware — فارسی در `fa`، لاتین در `en`.
6. **پیام خطا:** کلاینت منطق را فقط بر `error.code` بنا می‌کند و `message` را نمایش می‌دهد یا (برای کدهای شناخته‌شده) از ARB خودش ترجمه می‌کند؛ (مصوب) پیام‌های اپ از ARB هستند و `message` سرور fallback است.
7. **تست هم‌ترازی:** تست خودکار که کلیدهای ARB فارسی/انگلیسی یکسان باشند (`untranslated-messages-file`)؛ تست Backend که برای `Accept-Language: en/fa/نامعتبر` همان `error.code` و پیام درست برمی‌گردد؛ یک فهرست مشترک کدهای خطا (API.md §1) برای مقایسهٔ پوشش ترجمه.

### 4.3 تصمیم‌ها و موارد باز
تصمیم‌های P-16 در §7 و `DECISIONS.md` ثبت شده‌اند. **باز می‌مانند:** D4 (زمان‌بندی اجرای Backend زبان — تاریخ/PR تعیین نشده)، D6 (کتابخانهٔ HTTP و CI موبایل)، OQ-CAL، OQ-BRAND، OQ-SMS. بندهای این گزارش که خارج از این موارد «نیازمند تصمیم» می‌گفتند، پیش از مصوبه بودند.

## 5. تعامل با M2.7 (به‌روز پس از مصوبهٔ 2026-12-16)
> متن اولیه این بخش («`en` فقط اگر مالک بخواهد»، وابستگی Backend مشروط به نیاز `en`) پیش از مصوبه بود و منسوخ است؛ جایگزین آن:
- M2.7 فقط اسکلت است: ساختار `mobile/` طبق P-12 و ARCHITECTURE §5، RTL و تم پایه، i18n با **fa (پیش‌فرض) + en** (ARB + `gen_l10n`)، صفحهٔ ورود OTP متصل به API موجود (`/auth/otp/request|verify`، refresh، `/me`) با **OTP ساختگی** (OQ-SMS باز است؛ هیچ SMS واقعی).
- state: Riverpod 3.x بدون codegen (P-01)؛ بدون نمایش تاریخ شمسی تا OQ-CAL؛ فونت سیستم/متن‌باز تا OQ-BRAND.
- Backend زبان: `LocaleMiddleware`/gettext/`.po` مصوب است ولی اجرای آن **کار جدا و تحت D4 است و هنوز زمان‌بندی/ادعای اجرا نشده**. تا آن زمان اپ `Accept-Language` را می‌فرستد و برای خطاهای شناخته‌شده بر `error.code` + ARB تکیه می‌کند؛ `message` سرور فقط fallback است و رفتار `en` سرور ادعا نمی‌شود.

## 6. دامنهٔ دقیق M2.7 و معیارهای پذیرش (اجرا فقط پس از ادغام PR #19 در `main` و دستور شروع صریح مالک)
**در دامنه:** `mobile/` (Flutter) شامل: ساختار app/core/features/l10n؛ HTTP client (Dio یا `http` — انتخاب نیازمند تأیید مجدد و ثبت در DECISIONS §2)، auth interceptor با refresh rotation، ذخیرهٔ توکن در Keychain/Keystore (بستهٔ `flutter_secure_storage` تأیید نشده؛ پیشنهاد P-30)؛ تم/RTL؛ i18n با ARB؛ صفحات ورود OTP (با Fake)، و نمایش پروفایل (`GET /me`) و ویرایش پایه (`PATCH /me`)؛ تست‌های widget/golden برای صفحات اصلی RTL؛ CI موبایل (lint/test) **فقط با تأیید جدا**.
**خارج از دامنه:** Admin (M2.8)، Phase 03، فیچرهای post-MVP، OTP واقعی، pinning/obfuscation (فاز انتشار)، شمسی‌سازی (OQ-CAL)، هویت بصری (OQ-BRAND).
**الزامات غیرعملکردی (Issue #18، دستور تکمیلی مالک):** در M2.7 فقط PERF-01، 03، 09، 13، 16، 21، 23، 25 و طرح/baseline PERF-27 از [`docs/architecture/PERFORMANCE-AND-UX-NFR.md`](../architecture/PERFORMANCE-AND-UX-NFR.md) لازم‌اند؛ بقیه به فازهای API/جست‌وجو/فایل/استقرار یا پس از شواهد موکول شده‌اند.
**معیار پذیرش پیشنهادی:** `flutter analyze` و `flutter test` سبز؛ golden RTL فارسی؛ ورود با OTP ساختگی و نگهداری نشست؛ توکن در secure storage و نه در لاگ؛ هیچ پیام/متن ثابت خارج از ARB؛ `pubspec.lock` موجود؛ هیچ راز در مخزن؛ CI سبز در push و pull_request روی HEAD نهایی.

## 7. تصمیم‌های مالک — وضعیت پس از کامنت 2026-12-16T16:31:38Z (Issue #18)
| شناسه | وضعیت | نتیجه |
|---|---|---|
| D1 (=P-01) | **Approved** | Riverpod 3.x، بدون codegen؛ Provider/AsyncNotifier؛ Repository جدا |
| D2 | **تصمیم‌شده** | `fa` پیش‌فرض + `en` در MVP |
| D3 (=P-16) | **Approved** | ARB+`gen_l10n`، gettext/`.po`/`LocaleMiddleware`، تقدم locale، fallback `fa`، `error.code` پایدار |
| D4 | **باز (زمان‌بندی)** | مصوبه Backend locale را می‌پذیرد ولی PR/دستور اجرای آن را مشخص نکرده؛ تا آن زمان اپ `Accept-Language` می‌فرستد و بر `error.code`+ARB تکیه می‌کند |
| D5 | **تصمیم‌شده** | رقم‌ها locale-aware: فارسی در `fa`، لاتین در `en` |
| D6 | **باز** | کتابخانهٔ HTTP، بستهٔ `flutter_secure_storage` (P-30) و CI موبایل مجوز ندارند؛ پیشنهاد جدا در `DECISIONS.md` §2 و تأیید لازم است |
| D7 | **تصمیم‌شده با قید** | M2.7 بدون شمسی (OQ-CAL باز) و بدون فونت/هویت نهایی (OQ-BRAND باز) |

## 8. محدودیت‌های این گزارش
- فقط مستندات؛ هیچ بسته نصب و هیچ کد اجرا نشد؛ ادعای «سازگاری عملی» نمی‌شود.
- دادهٔ نسخه‌ها از fetch خلاصه‌ساز با ذخیرهٔ موقت است؛ برخی تاریخ‌ها نسبی/ناقص‌اند (علامت‌گذاری شد).
- مستندات آنلاین Django 5.2 به‌دلیل محدودیت ابزار دریافت نشد؛ رفتار از کد نصب‌شده خوانده شد.
- `NEXT.md` و گزارش M2.6 در همین PR با دستور تکمیلی Issue #18 همگام شدند (M2.6 ادغام‌شده با PR #17؛ M2.7 فقط تصمیم‌یار مستنداتی با کد مسدود)؛ در زمان نگارش اولیهٔ این گزارش هنوز کهنه بودند.
