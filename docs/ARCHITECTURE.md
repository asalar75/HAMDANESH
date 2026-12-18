# ARCHITECTURE — معماری HamDanesh

نسخه: 0.3 (اصلاح طبق D-18 تا D-23 و تأیید P-02، P-03، P-04، P-05، P-12، P-13) · این سند فناوری‌های تعیین‌شده را تغییر نمی‌دهد؛ پیشنهادهای جدید در `DECISIONS.md` ثبت می‌شوند.

> **معماری بلندمدت کامل حفظ شده است.** ستون «فاز» در جدول ماژول‌ها نشان می‌دهد کدام ماژول‌ها در MVP (D-18) پیاده‌سازی می‌شوند و کدام به فاز بعد موکول‌اند. ماژول خارج از MVP در MVP پیاده‌سازی نمی‌شود، اما جایگاه، مرز و وابستگی آن در این سند ثابت می‌ماند.

## 1. اصول

1. **Modular Monolith**: یک واحد استقرار، چند ماژول با مرز روشن؛ آمادهٔ استخراج به سرویس در آینده.
2. **سادگی عملیاتی (MVP کم‌هزینه)**: یک سرویس Backend، یک PostgreSQL، یک Redis.
3. **Stateless API**: وضعیت در DB/Redis؛ مقیاس افقی ممکن.
4. **امن‌بودن به‌صورت پیش‌فرض**: RBAC، audit، Idempotency، مدارک خصوصی.
5. **UTC + UUID** در همه‌جا؛ هرگاه تقویم شمسی نمایش داده شود، تبدیل فقط در کلاینت انجام می‌شود (نه در API/DB). **در صورت تصویب OQ-CAL نمایش تقویم در کلاینت انجام می‌شود؛ تا آن زمان نمایش شمسی خارج از دامنه است.**
6. **آمادهٔ بین‌المللی**: i18n و منطقهٔ زمانی در مدل داده (ارز: ستون `currency` در MVP حذف موقت است؛ D-23/OQ-09)، جداسازی اتصال‌دهنده‌های (adapter) سرویس‌های خارجی.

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
 Adapters (خارجی، غیرفعال در Phase 00): تحویل OTP (OQ-SMS)، PSP، Video/Voice (WebRTC)، AI
   (پس از MVP: Providerهای Push/SMS اعلان؛ D-21)
```

## 3. ماژول‌ها و مسئولیت‌ها

هر ماژول یک Django app است با نام زیر. ستون «وابسته به» تنها وابستگی‌های مجاز ورودی را نشان می‌دهد (از طریق service/public API، نه وارد کردن مدل).

| ماژول | مسئولیت | وابسته به | فاز |
|---|---|---|---|
| `common` | پایه‌ها: UUID، timestamp، Idempotency، outbox، خطاها، صفحه‌بندی، **`contracts`** (پورت‌ها و طرح رویدادهای بین‌ماژولی؛ §11) | — | MVP (01، 05) |
| `identity` | کاربر، OTP، نشست‌ها، دستگاه‌ها | common | MVP (02) |
| `rbac` | نقش، مجوز، انتساب | identity | MVP (02) |
| `catalog` | دسته‌بندی تخصص‌ها، برچسب‌ها | common | MVP (03) |
| `experts` | پروفایل متخصص، سوابق، نمونه‌کار، تعرفه | identity, catalog | MVP (03) |
| `documents` | مدارک، فایل‌ها، فرایند تأیید | identity, experts | MVP (03) |
| `booking` | ساعات کاری، اسلات، رزرو | experts, identity, common(contracts) | MVP (05) |
| `consultations` | جلسه مشاوره (متنی در MVP؛ تماس صوتی/تصویری پس از MVP) | booking, experts, common(contracts) | MVP (05) |
| `messaging` | گفتگو، پیام، بلادرنگ (متنی در MVP؛ پیوست پس از MVP) | consultations, identity | MVP (05) |
| `payments` | سفارش، پرداخت، بازپرداخت، PSP Adapter | identity, ledger, wallet, common(contracts) | MVP (06) |
| `ledger` | دفترکل دوطرفه، فقط-افزودنی | common | MVP (06) |
| `wallet` | کیف پول، برداشت/تسویه | ledger, identity | MVP (06) |
| `notifications` | Inbox اعلان درون‌برنامه‌ای (MVP؛ D-21) + پورت کانال‌ها؛ Providerهای Push/SMS و ترجیحات پس از MVP | identity | MVP: فقط Inbox (05) |
| `audit` | audit log و رویدادهای امنیتی | common | MVP (02) |
| `search` | ایندکس و جستجوی متخصص (محتوا پس از MVP) | experts, catalog | MVP (04) |
| `adminapi` | endpointهای مخصوص پنل ادمین (aggregate) | همهٔ ماژول‌ها (فقط خواندنی از service) | MVP هسته (03–06، 11) |
| `subscriptions` | پلن‌ها و اشتراک | payments, identity | پس از MVP |
| `social` | پست، لایک، نظر، دنبال‌کردن | identity, experts | پس از MVP (07) |
| `forums` | انجمن، پرسش‌وپاسخ | identity, social | پس از MVP (07) |
| `reviews` | امتیاز و نظر (OQ-06) | consultations, experts | پس از MVP (07) |
| `moderation` | گزارش، پرونده، اقدام، استیناف، تیکت پشتیبانی (OQ-07) | identity, rbac | پس از MVP (07/11) |
| `learning` | دوره، درس، وبینار | experts, payments | پس از MVP (08) |
| `organizations` | سازمان، اعضا، خدمات | identity, rbac, payments | پس از MVP (09) |
| `projects` | بازار پروژه، پیشنهاد، قرارداد، milestone — **D-20: در MVP فعال نمی‌شود؛ ماژول در معماری حفظ می‌شود** | experts, payments | پس از MVP (09) |
| `ai` | پیشنهاد/جستجوی معنایی | search | پس از MVP (10) |

نکتهٔ وابستگی: `booking` و `consultations` عمداً **به `payments` وابسته نیستند**؛ فقط به `common/contracts` وابسته‌اند (بخش 11) تا فاز 05 بدون پیاده‌سازی پرداخت کامل شود و وابستگی دوری یا ناقص ایجاد نشود.

### قواعد مرز ماژول
- ورود (import) مستقیم مدل ماژول دیگر ممنوع؛ فقط `module.services` / `module.selectors` / `module.events`.
- کلید خارجی دیتابیسی بین ماژول‌ها مجاز است (یکپارچگی)، اما دسترسی ORM از طریق service انجام می‌شود.
- وابستگی چرخه‌ای ممنوع؛ ارتباط معکوس با **رویداد دامنه** (domain event) و الگوی outbox.
- ابزار اجرای قاعده: `import-linter` در CI (**تأییدشده، P-02**). قراردادهای مرز (contracts) در پیکربندی `import-linter` تعریف می‌شوند و نقض آن‌ها CI را شکست می‌دهد.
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

در MVP فقط appهای ستون «فاز: MVP» در §3 ساخته می‌شوند. پوشه/جدول/API ماژول‌های «پس از MVP» (از جمله `projects`؛ D-20) در MVP ایجاد نمی‌شود، اما جایگاه آن‌ها در این ساختار رزرو شده است.

## 5. ساختار Mobile (Flutter، پیشنهادی)

> الزامات کارایی/UX/مقیاس‌پذیری (ماتریس PERF-01..27، با تفکیک مرحله و اولویت): [`docs/architecture/PERFORMANCE-AND-UX-NFR.md`](architecture/PERFORMANCE-AND-UX-NFR.md) — سند برنامه‌ریزی؛ هیچ مورد بدون تأیید و شواهد اجرا نمی‌شود.

```
mobile/lib/
  app/ (روتر، تم، RTL، localization)
  core/ (HTTP client، auth interceptor، storage امن، خطاها؛ ابزار تقویم/شمسی تا تعیین OQ-CAL ساخته نمی‌شود)
  features/
    auth/ profile/ experts/ search/ booking/ consultation/ chat/
    wallet/ payments/ social/ forums/ learning/ projects/ notifications/ support/
      └── data/ (api، repository) · domain/ (entity، usecase) · presentation/ (screens، state)
  l10n/ (ARB؛ fa پیش‌فرض + en در MVP؛ P-16 Approved)
```
- مدیریت state: **Riverpod 3.x بدون code generation** (P-01 Approved، 2026-12-16؛ `DECISIONS.md`).
- فیچرهای MVP: `auth profile experts search booking consultation chat wallet payments notifications`. فیچرهای `social forums learning projects` 🔜 پس از MVP و در MVP ساخته نمی‌شوند.
- توکن‌ها در Keychain/Keystore (ذخیرهٔ امن سیستم‌عامل). **بستهٔ مشخص `flutter_secure_storage` هنوز تأیید نشده است** و پیشنهاد P-30 در `DECISIONS.md` §2 است؛ تا تأیید، هیچ وابستگی افزوده نمی‌شود.
- ورودی/خروجی API همیشه UTC ISO-8601. **نمایش شمسی و انتخاب کتابخانهٔ تقویم جلالی خارج از دامنهٔ M2.7 و موکول به OQ-CAL (باز) است**؛ تا آن زمان کتابخانهٔ جلالی انتخاب/افزوده نمی‌شود. i18n طبق P-16: fa پیش‌فرض + en با ARB و `gen_l10n`.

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
REST تحت `/api/v1`، مستند با OpenAPI تولیدشده توسط `drf-spectacular` (**تأییدشده، P-03**)؛ schema در CI تولید و اعتبارسنجی می‌شود. جزئیات در `API.md`.

### 7.2 بلادرنگ
Django Channels + Redis channel layer؛ احراز هویت WebSocket با توکن کوتاه‌مدت؛ پیام‌ها ابتدا در DB ذخیره، سپس منتشر می‌شوند (ذخیره‌-سپس-پخش) تا از دست رفتن پیام رخ ندهد؛ کلاینت با `last_seq` همگام‌سازی می‌کند.

### 7.3 کارهای پس‌زمینه و رویداد
Redis به‌عنوان broker/صف. کارگر (worker): **Celery** (**تأییدشده، P-04**؛ افزودنی نسبت به فهرست اولیه با تأیید صریح مالک). Celery و Redis به‌صورت **زیرساخت قابل‌استفاده** فراهم می‌شوند؛ لازم نیست همهٔ عملیات MVP از ابتدا ناهمگام باشند و کار فقط وقتی به Celery سپرده می‌شود که لازم باشد (مثلاً انقضای hold رزرو، یادآوری‌ها، انتشار outbox، reconciliation). الگوی **Transactional Outbox**: رویداد در همان تراکنش DB ثبت و بعداً منتشر می‌شود.

### 7.4 Idempotency
جدول `idempotency_keys` (کلید + کاربر + مسیر + هش بدنه + پاسخ ذخیره‌شده). هدر `Idempotency-Key` برای POST پرداخت/رزرو/برداشت/ثبت پروژه اجباری. کلید تکراری با بدنهٔ متفاوت → 422.

### 7.5 مالی
`payments` سفارش/پرداخت را مدیریت می‌کند؛ هر اثر مالی توسط `ledger.services.post_entry()` به‌صورت دوطرفه و در یک تراکنش DB ثبت می‌شود. موجودی کیف پول از دفترکل مشتق/نگهداری و با `ledger` سازگار می‌ماند. جزئیات در `DATABASE.md`.

**واحد پول (D-19):** واحد مرجع داخلی **تومان** است؛ همهٔ مبالغ در کد، دیتابیس، API، دفترکل و گزارش‌ها عدد صحیح به تومان‌اند. قواعد:
1. تبدیل ریال/تومان **فقط** داخل Adapter هر درگاه (`payments/adapters/<psp>/`) انجام می‌شود؛ هیچ ماژول دیگری ضریب تبدیل نمی‌شناسد.
2. هر Adapter واحد و ضریب تبدیل درگاه خود را در مستند (`docstring` و `DEPLOYMENT.md`/مستند Adapter) ثبت می‌کند و تست واحد دارد (ورودی/خروجی تومان، درخواست و تأیید با ریال/تومان درگاه، گردکردن ممنوع: مبلغ باید بدون باقی‌مانده قابل تبدیل باشد وگرنه خطا).
3. نوع داده‌ای مبلغ در کد: عدد صحیح (مثلاً `int`/`Decimal` بدون اعشار) با نام صریح مثل `amount_toman`؛ در Adapterها نام‌های `amount_rial` و `amount_toman` جدا نگه داشته می‌شوند تا اختلاط رخ ندهد.
4. پیش از انتخاب درگاه نهایی، واحد و رفتار واقعی آن از مستند/قرارداد رسمی بررسی می‌شود (OQ-PSP-UNIT).

### 7.6 ذخیرهٔ فایل
S3-compatible با دو bucket منطقی: `private` (مدارک، قراردادها؛ بدون دسترسی عمومی؛ URL امضاشدهٔ کوتاه‌مدت؛ رمزنگاری سمت سرور) و `public` (تصویر پروفایل، رسانهٔ پست). بارگذاری مستقیم با presigned POST و اسکن/اعتبارسنجی نوع فایل.

### 7.7 جستجو
مرحلهٔ اول: PostgreSQL Full-Text Search + `pg_trgm` + نرمال‌سازی فارسی. در صورت نیاز بعداً موتور جستجوی مجزا؛ پشت `search.services` پنهان است.

### 7.8 زمان و محلی‌سازی
`timestamptz` UTC در همه جا. منطقهٔ زمانی متخصص (IANA، پیش‌فرض `Asia/Tehran`) برای تعریف ساعات کاری ذخیره می‌شود و اسلات‌ها به UTC تبدیل می‌شوند. متن‌ها با کلید ترجمه؛ پاسخ API پیام خطا را به‌صورت `code` پایدار + پیام محلی‌سازی‌شده می‌دهد.

### 7.9 نظارت و مشاهده‌پذیری
لاگ JSON با `request_id`، متریک (Prometheus-compatible)، Sentry-compatible خطایابی (خودمیزبان یا غیرفعال تا تأیید)، health endpointها.

## 8. مرز مقیاس‌پذیری و مسیر آینده

ترتیب پیشنهادی استخراج در صورت نیاز: `messaging/realtime` → `notifications` → `search` → `payments/ledger` (آخر و با احتیاط). هر ماژول با رابط service و رویداد مستقل شده تا استخراج کم‌هزینه باشد. بین‌المللی‌سازی: چندارزی از طریق فیلد `currency` و آداپتورهای PSP (در MVP فقط تومان؛ D-19).

## 9. وابستگی‌های خارجی (همه غیرفعال در Phase 00)

تحویل OTP (OQ-SMS)، PSP، WebRTC/Media server (پس از MVP)، ذخیره‌ساز S3، AI (پس از MVP). **Push و SMS اعلان در MVP وجود ندارند** (D-21) و در فازهای بعد به‌صورت Provider به پورت کانال‌های اعلان (§12) افزوده می‌شوند. هر وابستگی خارجی پشت یک interface (Adapter) با پیاده‌سازی Fake برای تست است. انتخاب ارائه‌دهنده‌ها در DECISIONS (سؤالات حل‌نشده) است.

## 10. نمودار وابستگی ماژول‌ها (خلاصه)

```
common ─┬─ identity ─ rbac
        ├─ catalog ─ experts ─ documents
        ├─ audit
        └─ ledger ─ wallet ─ payments ─ subscriptions
experts ─ booking ─ consultations ─ messaging
common(contracts) ─ booking, consultations   (06 → 05: payments پیاده‌سازی‌کنندهٔ قرارداد)
consultations ─ reviews [پس از MVP]
experts/payments ─ learning, projects [پس از MVP]
identity/experts ─ social ─ forums [پس از MVP]
identity/rbac ─ organizations, moderation [پس از MVP]
experts/catalog ─ search [MVP] ; social ─ search/ai [پس از MVP]
```

## 11. قرارداد بین رزرو/مشاوره (فاز 05) و پرداخت (فاز 06)

هدف: `booking`/`consultations` (فاز 05) با پرداخت کار کنند، بدون اینکه پرداخت ناقص پیاده‌سازی شود یا وابستگی دوری بین فازها پیش بیاید. جهت وابستگی: **06 → 05** (فاز 06 قرارداد فاز 05 را پیاده‌سازی می‌کند). (پیشنهاد P-17؛ مرزبندی اصلی طبق دستور مالک.)

### 11.1 محل قرارداد
`apps/common/contracts/` (shared kernel) شامل:
- `payments.py`: پورت `PaymentsPort` (Protocol) و DTOها؛
- `events.py`: طرح رویدادها با نسخه (مثلاً `payment.succeeded.v1`)؛
- `tests/`: **تست‌های قرارداد** که روی هر پیاده‌سازی پورت اجرا می‌شوند.

ماژول‌های `booking`/`consultations` فقط این پورت را فرا می‌خوانند؛ `payments` (فاز 06) آن را پیاده‌سازی می‌کند. هیچ‌یک مدل دیگری را import نمی‌کند.

### 11.2 پورت `PaymentsPort` (طرح مفهومی؛ امضای نهایی در Phase 05)
| متد | ورودی کلیدی | خروجی/اثر |
|---|---|---|
| `create_order` | `user_id`, `kind` (`booking`/`consultation`), `reference_type`, `reference_id`, `amount_toman: int`, `idempotency_key`, `expires_at` | `order_id` و وضعیت؛ idempotent بر اساس کلید |
| `get_order_status` | `order_id` | `created / pending_payment / paid / cancelled / expired / refunded / partially_refunded` |
| `cancel_order` | `order_id`, `reason` | لغو سفارش پرداخت‌نشده |
| `request_refund` | `order_id`, `amount_toman`, `idempotency_key`, `reason` | ثبت درخواست بازپرداخت (اجرا در 06) |

### 11.3 رویدادها (از طریق outbox؛ حداقل یک‌بار تحویل؛ مصرف‌کننده Idempotent)
| رویداد | تولیدکننده | مصرف‌کننده | محتوا (خلاصه) |
|---|---|---|---|
| `payment.succeeded` | payments (06) / Fake (05، فقط تست) | booking/consultations | `order_id`, `reference_*`, `amount_toman` |
| `payment.failed` | payments | booking/consultations | `order_id`, `failure_code` |
| `order.expired` | payments | booking | `order_id` |
| `refund.processed` | payments | booking/consultations | `order_id`, `amount_toman` |
| `booking.confirmed` | booking | notifications | `booking_id` |
| `booking.expired` | booking | payments | `booking_id`, `order_id` (لغو سفارش) |
| `booking.cancelled` | booking | payments | `booking_id`, `order_id`, **`refund_percent`** (طبق سیاست لغو) |
| `consultation.completed` | consultations | payments | `consultation_id`, `order_id`, `amount_toman`, `release_after` (پایان پنجرهٔ اعتراض) |
| `consultation.disputed` | consultations | payments | `consultation_id`, `order_id` (توقف آزادسازی) |
| `dispute.resolved` | consultations (از اقدام ادمین) | payments | `consultation_id`, `resolution` (`release_to_expert`/`refund_to_client`/`split`) |

### 11.4 مسئولیت‌ها به تفکیک فاز
**فاز 05 (تعریف قرارداد + رزرو/مشاوره):**
- ماشین وضعیت `booking`: `held → confirmed | expired | cancelled`؛ hold با `hold_expires_at` و job انقضا؛ قفل اسلات با `EXCLUDE`.
- `held → confirmed` **فقط** هنگام دریافت `payment.succeeded` (هیچ تأیید دستی/مستقیم).
- snapshot قیمت به تومان صحیح؛ `order_id` به‌صورت `uuid NULL` **بدون FK**.
- محاسبهٔ سیاست لغو و انتشار `booking.cancelled` با `refund_percent`.
- پنجرهٔ اعتراض (`dispute_window_ends_at`) و رویدادهای `consultation.*`.
- `FakePaymentsAdapter` برای dev/test؛ در محیط‌های غیرتست ثبت نمی‌شود.
- **ممنوع در 05:** جدول/کد `ledger_*`, `payments_*`, `wallet_*`، تماس با PSP، ثبت ورودی دفترکل.

**فاز 06 (پیاده‌سازی پرداخت):**
- `ledger_*` (فقط-افزودنی)، `wallet_*`، `payments_*`؛ پیاده‌سازی واقعی `PaymentsPort`.
- مهاجرت افزودن FK: `booking_bookings.order_id` و `consultations_consultations.order_id` → `payments_orders`.
- Adapter درگاه (تبدیل ریال/تومان فقط اینجا؛ D-19)؛ webhook و reconciliation.
- escrow، کمیسیون، آزادسازی پس از `consultation.completed` + `release_after`؛ توقف با `consultation.disputed`؛ اجرای `dispute.resolved`.
- بازپرداخت با سند معکوس بر اساس `refund_percent`؛ تسویه و برداشت.
- حذف Fake از مسیر اجرا؛ اجرای **همان تست‌های قرارداد** روی پیاده‌سازی واقعی.

### 11.5 حالت‌های مرزی که باید در تست قرارداد پوشش داده شوند
1. پرداخت دیرهنگام پس از `booking.expired` ⇒ رزرو تأیید نمی‌شود و بازپرداخت کامل درخواست می‌شود.
2. `payment.succeeded` تکراری ⇒ اثر دوم ندارد (Idempotent).
3. مبلغ رویداد با snapshot قیمت نمی‌خواند ⇒ رزرو تأیید نمی‌شود و رخداد امنیتی ثبت می‌شود.
4. `booking.cancelled` با `refund_percent` = 0 تا 100 ⇒ نتیجهٔ بازپرداخت درست و بدون ریال/تومان اشتباه.
5. اختلاف در پنجرهٔ اعتراض ⇒ آزادسازی انجام نمی‌شود تا `dispute.resolved`.

## 12. معماری اعلان‌ها (D-21)

**MVP:** فقط **Inbox درون‌برنامه‌ای**. Push و SMS پیاده‌سازی نمی‌شوند، ولی معماری افزودن Provider را حفظ می‌کند.

### 12.1 اجزا
- **`notifications.services.notify(user_id, kind, level, title, body, data, dedup_key)`**: تنها نقطهٔ ایجاد اعلان؛ یک ردیف در `notifications_notifications` می‌نویسد (Idempotent با `dedup_key`).
- **مصرف‌کنندهٔ رویدادها**: اعلان‌ها از رویدادهای دامنه (outbox) ساخته می‌شوند: `booking.confirmed`، `booking.expired`، `payment.succeeded`، `payment.failed`، `refund.processed`، `consultation.*` و ... (§11.3). ماژول‌های دیگر `notifications` را import نمی‌کنند؛ فقط رویداد منتشر می‌کنند.
- **پورت کانال‌ها** `NotificationChannel` (Protocol): `send(notification, recipient) -> DeliveryResult`. **در MVP فقط کانال درون‌برنامه‌ای** (نوشتن Inbox) ثبت می‌شود؛ هیچ Adapter برای Push/SMS ساخته یا ثبت نمی‌شود.
- **رجیستری کانال‌ها**: پیکربندی‌محور (`NOTIFICATION_CHANNELS`)؛ در MVP فقط `inapp`.

### 12.2 افزودن Provider در آینده (پس از MVP)
افزودن `PushChannel`/`SmsChannel` فقط شامل: پیاده‌سازی پورت، افزودن جدول‌های `notifications_deliveries` و `notifications_preferences` و ستون‌های `identity_devices.push_*`، ثبت در رجیستری، و کار Celery برای ارسال/retry است؛ منطق دامنه و رویدادها تغییر نمی‌کنند. انتخاب ارائه‌دهنده در OQ-PUSH/OQ-SMS.

### 12.3 قواعد
1. اعلان‌های حیاتی رزرو و پرداخت (`level=critical`) همیشه در Inbox ایجاد می‌شوند.
2. هر اعلان نوع (`kind`)، زمان ایجاد و وضعیت خوانده‌شدن (`read_at`) دارد.
3. اعلان داده‌ی حساس (مدارک، شماره حساب، متن مشاوره) نمی‌گیرد؛ فقط ارجاع.
4. تحویل OTP ورود به این معماری اعلان تعلق ندارد؛ پورت جداگانهٔ احراز هویت است (OQ-SMS).

