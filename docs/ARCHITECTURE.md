# ARCHITECTURE — معماری HamDanesh

نسخه: 0.1 (Phase 00) · این سند فناوری‌های تعیین‌شده را تغییر نمی‌دهد؛ پیشنهادهای جدید در `DECISIONS.md` ثبت می‌شوند.

## 1. اصول

1. **Modular Monolith**: یک واحد استقرار، چند ماژول با مرز روشن؛ آمادهٔ استخراج به سرویس در آینده.
2. **سادگی عملیاتی (MVP کم‌هزینه)**: یک سرویس Backend، یک PostgreSQL، یک Redis.
3. **Stateless API**: وضعیت در DB/Redis؛ مقیاس افقی ممکن.
4. **امن‌بودن به‌صورت پیش‌فرض**: RBAC، audit، Idempotency، مدارک خصوصی.
5. **UTC + UUID** در همه‌جا؛ نمایش شمسی فقط در کلاینت.
6. **آمادهٔ بین‌المللی**: i18n، ارز و منطقهٔ زمانی در مدل داده، جداسازی اتصال‌دهنده‌های (adapter) سرویس‌های خارجی.

## 2. نمای کلی

```
 Flutter App (Android/iOS)        Admin Web (React/Next.js)
          │  HTTPS (REST /api/v1)  │
          │  WebSocket (/ws)       │
          ▼                        ▼
 ┌──────────────────────────────────────────────┐
 │ Reverse proxy (TLS, rate limit)              │
 └──────────────┬───────────────────────────────┘
                ▼
 ┌──────────────────────────────────────────────┐
 │ Django (ASGI)  ── Modular Monolith           │
 │  REST API (DRF)  | Channels (WebSocket)      │
 │  Modules: identity, rbac, experts, ...       │
 └───────┬───────────┬───────────┬──────────────┘
         │           │           │
     PostgreSQL    Redis      S3-compatible
   (داده، دفترکل)  (cache،   (فایل‌ها: مدارک
                   channel     خصوصی، رسانه
                   layer،      عمومی)
                   queue)
         ▲
 Background workers (همان کد، پروسهٔ جدا): اعلان، تسویه، reconciliation، ایندکس، پاک‌سازی
         │
 Adapters (خارجی، غیرفعال در Phase 00): SMS/OTP، PSP، Push، Video/Voice (WebRTC)، AI
```

## 3. ماژول‌ها و مسئولیت‌ها

هر ماژول یک Django app است با نام زیر. ستون «وابسته به» تنها وابستگی‌های مجاز ورودی را نشان می‌دهد (از طریق service/public API، نه وارد کردن مدل).

| ماژول | مسئولیت | وابسته به |
|---|---|---|
| `common` | پایه‌ها: UUID، timestamp، Idempotency، outbox، خطاها، صفحه‌بندی | — |
| `identity` | کاربر، OTP، نشست‌ها، دستگاه‌ها | common |
| `rbac` | نقش، مجوز، انتساب | identity |
| `catalog` | دسته‌بندی تخصص‌ها، برچسب‌ها | common |
| `experts` | پروفایل متخصص، سوابق، نمونه‌کار، تعرفه | identity, catalog |
| `documents` | مدارک، فایل‌ها، فرایند تأیید | identity, experts |
| `booking` | ساعات کاری، اسلات، رزرو | experts, identity |
| `consultations` | جلسه مشاوره، تماس | booking, experts, payments |
| `messaging` | گفتگو، پیام، پیوست، بلادرنگ | consultations, identity |
| `payments` | سفارش، پرداخت، بازپرداخت، PSP | identity, ledger, wallet |
| `ledger` | دفترکل دوطرفه، فقط-افزودنی | common |
| `wallet` | کیف پول، برداشت/تسویه | ledger, identity |
| `subscriptions` | پلن‌ها و اشتراک | payments, identity |
| `social` | پست، لایک، نظر، دنبال‌کردن | identity, experts |
| `forums` | انجمن، پرسش‌وپاسخ | identity, social |
| `reviews` | امتیاز و نظر | consultations, experts |
| `learning` | دوره، درس، وبینار | experts, payments |
| `organizations` | سازمان، اعضا، خدمات | identity, rbac, payments |
| `projects` | بازار پروژه، پیشنهاد، قرارداد، milestone | experts, payments |
| `notifications` | اعلان‌ها، ترجیحات، ارسال | identity |
| `moderation` | گزارش، پرونده، اقدام، استیناف، تیکت پشتیبانی | identity, rbac |
| `audit` | audit log و رویدادهای امنیتی | common |
| `search` | ایندکس و جستجوی متخصص/محتوا | experts, catalog, social |
| `ai` | پیشنهاد/جستجوی معنایی (فاز 10) | search |
| `adminapi` | endpointهای مخصوص پنل ادمین (aggregate) | همهٔ ماژول‌ها (فقط خواندنی از service) |

### قواعد مرز ماژول
- ورود (import) مستقیم مدل ماژول دیگر ممنوع؛ فقط `module.services` / `module.selectors` / `module.events`.
- کلید خارجی دیتابیسی بین ماژول‌ها مجاز است (یکپارچگی)، اما دسترسی ORM از طریق service انجام می‌شود.
- وابستگی چرخه‌ای ممنوع؛ ارتباط معکوس با **رویداد دامنه** (domain event) و الگوی outbox.
- ابزار اجرای قاعده: `import-linter` (پیشنهاد؛ DECISIONS).
- تراکنش مالی فقط از `ledger.services` نوشته می‌شود.

## 4. ساختار Backend (پیشنهادی)

```
backend/
  manage.py
  config/
    settings/{base,dev,test,prod}.py
    urls.py  asgi.py  wsgi.py
  apps/
    common/ identity/ rbac/ catalog/ experts/ documents/ booking/
    consultations/ messaging/ payments/ ledger/ wallet/ subscriptions/
    social/ forums/ reviews/ learning/ organizations/ projects/
    notifications/ moderation/ audit/ search/ ai/ adminapi/
      └── هر ماژول:
          models/ (یا models.py)
          services.py      ← منطق کسب‌وکار (نقطهٔ ورود ماژول)
          selectors.py     ← خواندن/کوئری
          api/{views,serializers,urls,permissions}.py
          events.py        ← رویدادهای دامنه
          tasks.py         ← کارهای پس‌زمینه
          adapters/        ← اتصال‌دهنده‌های خارجی
          tests/
  tests/ (یکپارچگی و E2E)
  Dockerfile  pyproject.toml  .env.example
```

لایه‌بندی: `api (view/serializer) → services → models/selectors`. view هیچ منطق کسب‌وکار ندارد.

## 5. ساختار Mobile (Flutter، پیشنهادی)

```
mobile/lib/
  app/ (روتر، تم، RTL، localization)
  core/ (HTTP client، auth interceptor، storage امن، خطاها، jalali util)
  features/
    auth/ profile/ experts/ search/ booking/ consultation/ chat/
    wallet/ payments/ social/ forums/ learning/ projects/ notifications/ support/
      └── data/ (api، repository) · domain/ (entity، usecase) · presentation/ (screens، state)
  l10n/ (fa اولیه؛ en بعداً)
```
- مدیریت state: انتخاب در Phase 01 (پیشنهاد: Riverpod؛ DECISIONS).
- توکن‌ها در Keychain/Keystore (`flutter_secure_storage`).
- نمایش شمسی با کتابخانهٔ تقویم جلالی؛ ورودی/خروجی API همیشه UTC.

## 6. ساختار Admin (React/Next.js، پیشنهادی)

```
admin/
  app/ (مسیرها: users، experts، verification، finance، moderation، audit، catalog، reports)
  components/ lib/ (api client تولیدشده از OpenAPI)
```
- فقط به `/api/v1/admin/*` دسترسی دارد؛ ورود جدا، 2FA برای نقش‌های حساس (فاز مناسب).
- مجوز هر صفحه/عمل از permissionهای RBAC خوانده می‌شود.

## 7. ارتباطات و الگوهای کلیدی

### 7.1 API
REST تحت `/api/v1`، مستند با OpenAPI (drf-spectacular، پیشنهاد). جزئیات در `API.md`.

### 7.2 بلادرنگ
Django Channels + Redis channel layer؛ احراز هویت WebSocket با توکن کوتاه‌مدت؛ پیام‌ها ابتدا در DB ذخیره، سپس منتشر می‌شوند (ذخیره‌-سپس-پخش) تا از دست رفتن پیام رخ ندهد؛ کلاینت با `last_seq` همگام‌سازی می‌کند.

### 7.3 کارهای پس‌زمینه و رویداد
Redis به‌عنوان صف. کارگر (worker) پیشنهادی: Celery (افزودنی نسبت به فهرست اولیه → DECISIONS: P-04). الگوی **Transactional Outbox**: رویداد در همان تراکنش DB ثبت و بعداً منتشر می‌شود.

### 7.4 Idempotency
جدول `idempotency_keys` (کلید + کاربر + مسیر + هش بدنه + پاسخ ذخیره‌شده). هدر `Idempotency-Key` برای POST پرداخت/رزرو/برداشت/ثبت پروژه اجباری. کلید تکراری با بدنهٔ متفاوت → 422.

### 7.5 مالی
`payments` سفارش/پرداخت را مدیریت می‌کند؛ هر اثر مالی توسط `ledger.services.post_entry()` به‌صورت دوطرفه و در یک تراکنش DB ثبت می‌شود. موجودی کیف پول از دفترکل مشتق/نگهداری و با `ledger` سازگار می‌ماند. جزئیات در `DATABASE.md`.

### 7.6 ذخیرهٔ فایل
S3-compatible با دو bucket منطقی: `private` (مدارک، قراردادها؛ بدون دسترسی عمومی؛ URL امضاشدهٔ کوتاه‌مدت؛ رمزنگاری سمت سرور) و `public` (تصویر پروفایل، رسانهٔ پست). بارگذاری مستقیم با presigned POST و اسکن/اعتبارسنجی نوع فایل.

### 7.7 جستجو
مرحلهٔ اول: PostgreSQL Full-Text Search + `pg_trgm` + نرمال‌سازی فارسی. در صورت نیاز بعداً موتور جستجوی مجزا؛ پشت `search.services` پنهان است.

### 7.8 زمان و محلی‌سازی
`timestamptz` UTC در همه جا. منطقهٔ زمانی متخصص (IANA، پیش‌فرض `Asia/Tehran`) برای تعریف ساعات کاری ذخیره می‌شود و اسلات‌ها به UTC تبدیل می‌شوند. متن‌ها با کلید ترجمه؛ پاسخ API پیام خطا را به‌صورت `code` پایدار + پیام محلی‌سازی‌شده می‌دهد.

### 7.9 نظارت و مشاهده‌پذیری
لاگ JSON با `request_id`، متریک (Prometheus-compatible)، Sentry-compatible خطایابی (خودمیزبان یا غیرفعال تا تأیید)، health endpointها.

## 8. مرز مقیاس‌پذیری و مسیر آینده

ترتیب پیشنهادی استخراج در صورت نیاز: `messaging/realtime` → `notifications` → `search` → `payments/ledger` (آخر و با احتیاط). هر ماژول با رابط service و رویداد مستقل شده تا استخراج کم‌هزینه باشد. بین‌المللی‌سازی: چندارزی از طریق فیلد `currency` و آداپتورهای PSP.

## 9. وابستگی‌های خارجی (همه غیرفعال در Phase 00)

SMS/OTP، PSP، Push، WebRTC/Media server، ذخیره‌ساز S3، ایمیل (اختیاری)، AI. هرکدام پشت یک interface (Adapter) با پیاده‌سازی Fake برای تست. انتخاب ارائه‌دهنده‌ها در DECISIONS (سؤالات حل‌نشده) است.

## 10. نمودار وابستگی ماژول‌ها (خلاصه)

```
common ─┬─ identity ─ rbac
        ├─ catalog ─ experts ─ documents
        ├─ audit
        └─ ledger ─ wallet ─ payments ─ subscriptions
experts ─ booking ─ consultations ─ messaging
consultations ─ reviews
experts/payments ─ learning, projects
identity/experts ─ social ─ forums
identity/rbac ─ organizations, moderation
experts/catalog/social ─ search ─ ai
```
