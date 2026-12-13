# بازبینی مستقل PR #5 — Phase 02 گام اول (M2.1/M2.2)

## هدف
بازبینی مستقیم و سخت‌گیرانهٔ کد واقعی PR #5 پیش از هر تصمیم ادغام. این دستور مجوز اصلاح محدود است، نه مجوز Merge یا ادامهٔ milestoneها.

## مبنا و وضعیت
- مخزن: `asalar75/HAMDANESH`
- PR: #5 — `hamdanesh-phase-02` به `main`
- Head شناخته‌شده هنگام ثبت: `7d0d68681cbe737dad9c24ba3440cd12c00adefb`
- Base شناخته‌شده: `4425a4bba4a2fb5326db8cead615cd9b55641954`
- ابتدا وضعیت فعلی main، head، PR و CI را دوباره از GitHub بخوان؛ اگر تغییر کرده، همان نسخهٔ جدید را مبنا قرار بده.
- PR #4 را دست‌نخورده بگذار. main را تغییر نده. هیچ PR را Merge نکن.

## محدودهٔ بازبینی
تمام 30 فایل PR #5، با تمرکز ویژه بر:
1. OTP lifecycle و race conditions: درخواست همزمان برای یک شماره، supersede کردن challenge قبلی، شکست/timeout تحویل Fake، مصرف یک‌باره، سقف تلاش، lock escalation، و رفتار در Redis outage.
2. Rate limit: اتمیک بودن کل سیاست، ترتیب اعمال cooldown و سقف‌های phone/IP، امکان دور زدن با درخواست همزمان، TTLها، retry-after و fail-closed.
3. حریم خصوصی و امنیت: HMAC key، عدم ذخیره/افشای OTP یا شماره در log/response/Redis keys، constant-time compare، enumeration resistance، account status و خطاهای عمومی.
4. Production safety: هر مسیر انتخاب Fake باید در prod غیرممکن بماند؛ تنظیمات ناقص/نامعتبر fail-closed؛ secret env و نمونهٔ .env بدون secret واقعی.
5. مدل و migration: تطابق DATABASE.md، UUIDv4، CHECK/index، reversible migration، سازگاری با common و import-linter.
6. API/OpenAPI: قرارداد ورودی/خروجی و statusها، عدم انتشار verify/token endpoint قبل از P-06.
7. تست‌ها: ادعاهای report را با تست واقعی و CI تطبیق بده؛ تست concurrency و rate limit باید deterministic و معنادار باشد.
8. مستندات: گزارش Phase02 و CHANGELOG/NEXT/README نباید وضعیت جاری Phase02 را «شروع‌نشده» نشان دهند؛ متن‌های قدیمی را در صورت لزوم با برچسب تاریخی نگه دار.

## مواردی که نیازمند تصمیم مالک‌اند؛ خودسرانه تعیین نکن
- پیش‌فرض‌های rate limit گزارش‌شده: 10 درخواست/روز/شماره، 30 درخواست/ساعت/IP، قفل پایه 300 ثانیه و سقف 24 ساعت. این‌ها مصوبه نیستند. بررسی کن آیا باید configurable بمانند و آیا مقدار پیش‌فرض موقت ریسک غیرقابل‌قبول دارد؛ پیشنهاد را با دلیل در گزارش/کامنت بیاور، اما DECISIONS.md را تغییر نده.
- سیاست IP پشت reverse proxy و اعتماد به X-Forwarded-For.
- وضعیت کاربر deactivated در ورود، و معنای دقیق account_restricted.
- اختلاف AC-01 با سقف 5 در SECURITY/DATABASE.
- OQ-SMS و P-06/P-01/P-15/P-16 همچنان باز و gateهای مربوط پابرجا هستند.

## اقدام
- اگر defect قطعی امنیتی/درستی/قراردادی پیدا شد، فقط اصلاح حداقلی در همان PR #5 و همان شاخه انجام بده؛ تست regression اضافه کن.
- اگر مورد نیازمند تصمیم مالک است، کد را به‌جای حدس تغییر نده؛ در گزارش و کامنت PR صریحاً «نیازمند تصمیم مالک» ثبت کن.
- اگر defect مسدودکننده‌ای نیست، کد را بی‌دلیل تغییر نده.
- به‌روزرسانی مستندات فقط برای رفع تناقض واقعی و فقط در همین PR مجاز است.
- اجرای M2.3–M2.8 ممنوع؛ هیچ endpoint/session/refresh/RBAC/audit/profile/Flutter/Admin اضافه نکن.
- P/OQ را Approved نکن و DECISIONS.md را تغییر نده.

## اعتبارسنجی و تحویل
- تست‌های هدفمند regression و کل CI را روی head نهایی اجرا/بررسی کن.
- گزارش `docs/reports/PHASE-02-REVIEW.md` را بساز: یافته‌ها با severity، فایل/خط، شواهد، اصلاح انجام‌شده یا تصمیم لازم؛ نتیجهٔ CI و محدودیت بازبینی.
- یک کامنت خلاصهٔ فارسی در PR #5 ثبت کن.
- PR #5 باز بماند؛ Merge نکن.
- در پایان SHA نهایی، فایل‌های تغییرکرده، CI، یافته‌های مسدودکننده/غیرمسدودکننده، و تأیید عدم تغییر main را گزارش کن.
