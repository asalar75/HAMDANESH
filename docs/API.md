# API — استانداردهای API (HamDanesh)

نسخه: 0.3 (اصلاح طبق D-18 تا D-23) · پیاده‌سازی در Phase 01 به بعد؛ مستند زنده در OpenAPI/Swagger (`/api/v1/schema/`, `/api/v1/docs/`) تولید می‌شود و در صورت اختلاف، OpenAPI تولیدشده مرجع نهایی است و این سند به‌روز می‌شود.

## 1. اصول

- REST روی HTTPS، JSON با UTF-8، `Content-Type: application/json`.
- نسخه‌بندی در مسیر: `/api/v1/…`. تغییر ناسازگار ⇒ `v2`؛ نسخهٔ قبلی حداقل ۶ ماه فعال و با `Deprecation`/`Sunset` header اعلام می‌شود.
- نام منابع: اسم جمع، `kebab-case`؛ فیلدهای JSON: `snake_case`؛ شناسه‌ها UUID.
- همهٔ زمان‌ها: ISO-8601 UTC با پسوند `Z` (مثال `2026-11-19T09:30:00Z`). کلاینت به شمسی تبدیل می‌کند.
- پول (**D-19**): همهٔ مبالغ **عدد صحیح به تومان** هستند و **نام هر فیلد مبلغ پسوند `_toman` دارد** تا واحد بدون ابهام باشد (مثال: `"price_toman": 150000` یعنی ۱۵۰٬۰۰۰ تومان؛ `amount_toman`, `balance_toman`, `fee_toman`)؛ هرگز اعشاری. API هرگز ریال نمی‌پذیرد و برنمی‌گرداند؛ تبدیل ریال/تومان فقط در Adapter درگاه پرداخت است. در OpenAPI توضیح هر فیلد مبلغ باید عبارت «تومان» را داشته باشد و پارامترهای فیلتر/مرتب‌سازی مبلغ هم همین پسوند را دارند (`price_max_toman`, `sort=price_toman`). اینکه فیلد/کد ارز (`currency`، مقدار `IRT` فقط پیشنهادی و تأییدنشده) هم در پاسخ‌ها بیاید در OQ-09 باز است (ستون `currency` طبق D-23 از ۱۱ جدول MVP حذف شده است، پس API در MVP هیچ فیلد `currency` منتشر نمی‌کند) و تا نهایی‌شدن آن در پاسخ‌ها نیست.
- **محدودهٔ MVP (D-18):** فقط endpointهای برچسب 🟢 در نسخهٔ اول پیاده‌سازی می‌شوند؛ endpointهای برچسب 🔜 طراحی آینده‌اند و در MVP وجود ندارند (AC-12).
- مسیر مدیریت: `/api/v1/admin/…` (جدا از API عمومی، مجوزهای جدا).
- WebSocket: `/ws/v1/…`.

## 2. هدرها

| هدر | کاربرد |
|---|---|
| `Authorization: Bearer <access_token>` | احراز هویت |
| `Accept-Language: fa` (پیش‌فرض) / `en` | زبان پیام‌های خطا و محتوای کاتالوگ |
| `Idempotency-Key: <uuid>` (UUIDv4) | **اجباری** برای `POST` پرداخت، رزرو، برداشت، ثبت پروژه/پیشنهاد، بازپرداخت؛ اختیاری برای سایر `POST`ها |
| `X-Request-ID` | شناسهٔ ردیابی (اگر نیامد، سرور می‌سازد و در پاسخ برمی‌گرداند) |
| `X-App-Platform`, `X-App-Version` | اطلاعات کلاینت (پشتیبانی از ارتقای اجباری) |
| `RateLimit-Limit/Remaining/Reset`, `Retry-After` | در پاسخ‌های محدودیت نرخ |

## 3. احراز هویت

- ورود با موبایل و OTP؛ خروجی: **access token** کوتاه‌عمر (پیشنهاد ۱۵ دقیقه) و **refresh token** چرخشی (rotation) با تشخیص استفادهٔ مجدد (DECISIONS: P-06).
- **پیاده‌سازی M2.3 (P-06، تأییدشده):** access token = JWT با `alg=HS256` (allowlist ثابت؛ `alg` توکن هرگز مرجع نیست)، `kid` در هدر، claimهای `sub,sid,iat,exp,iss,aud,jti` (همه الزامی)، عمر پیش‌فرض ۹۰۰ ثانیه (قابل‌پیکربندی). refresh token = رشتهٔ opaque تصادفی (CSPRNG)، فقط در پاسخ ورود/چرخش یک‌بار به کلاینت داده می‌شود. **ابطال فوری:** در هر درخواست احرازشده وضعیت ردیف نشست و کاربر هم بررسی می‌شود (access token «کاملاً stateless» نیست؛ هزینه: یک lookup ایندکس‌دار).
- خطاها: `otp/verify` → 400 `otp_invalid`، 429 `otp_attempts_exceeded`، 403 `account_restricted`؛ `token/refresh` → 401 `invalid_refresh_token` (نامعتبر/منقضی/ابطال‌شده/replay بدون تمایز)، 403 `account_restricted`؛ endpointهای 🔒 بدون/با توکن نامعتبر → 401 `unauthenticated` با `WWW-Authenticate: Bearer`؛ `DELETE /auth/sessions/{id}` برای نشست دیگران یا ناموجود → 404؛ `logout` و ابطال نشست → 204. **M2.4:** `user.roles` در پاسخ `otp/verify` کدهای نقش‌های **فعال** واقعی کاربر است (نقش لغوشده نمی‌آید، مجوزها افشا نمی‌شوند)؛ طبق P-23 (مصوب) هر کاربر جدید در همان login نقش `client` می‌گیرد (`roles: ["client"]`)؛ نقش revoke‌شده با login بعدی بازنمی‌گردد. هیچ endpoint عمومی برای اعطا/لغو نقش وجود ندارد؛ `POST /admin/users/{id}/roles` به فاز ادمین موکول است (فقط سرویس داخلی ساخته شد)؛ فیلد `device` در verify پذیرفته ولی فعلاً نادیده گرفته می‌شود (`identity_devices` پیاده نشده).
- refresh token در دیتابیس فقط به‌صورت هش (`identity_sessions`)؛ استفادهٔ مجدد از refresh قدیمی ⇒ ابطال کل نشست + رویداد امنیتی.
- WebSocket: توکن کوتاه‌مدت یک‌بارمصرف از `POST /api/v1/realtime/tickets`.
- پنل ادمین: ورود جدا، سیاست نشست سخت‌گیرانه‌تر، 2FA برای نقش‌های حساس (فاز ۱۱/۱۲).

### مجوزها (Authorization)
1. **احراز نقش/مجوز RBAC** (مثلاً `documents.credential.review`) در لایهٔ permission هر view و دوباره در service.
2. **مالکیت منبع** (object-level): کاربر فقط به منابع خود یا منابع مجاز دسترسی دارد (جلوگیری از IDOR).
3. **وضعیت حساب**: `suspended/banned/deactivated` ⇒ `403 account_restricted` (مصوبهٔ مالک 2026-12-13، `docs/DECISIONS.md`). عمر مطلق نشست ۳۰ روز است و با refresh تمدید نمی‌شود.
پاسخ برای منبع غیرمجاز: `404` (برای جلوگیری از افشای وجود) یا `403` طبق حساسیت.

## 4. قالب پاسخ

### موفق (تک‌منبع)
```json
{ "data": { "id": "0b5f…", "…": "…" } }
```

### موفق (لیست، صفحه‌بندی cursor)
```json
{
  "data": [ { "id": "…" } ],
  "meta": { "next_cursor": "eyJ…", "has_more": true, "limit": 20 }
}
```

### خطا (بر پایهٔ ایدهٔ RFC 7807، با کد پایدار)
```json
{
  "error": {
    "code": "validation_error",
    "message": "ورودی نامعتبر است.",
    "details": [ { "field": "phone", "code": "invalid_phone", "message": "شمارهٔ موبایل نامعتبر است." } ],
    "request_id": "7c1d…"
  }
}
```
`code` پایدار و مستقل از زبان است؛ `message` محلی‌سازی می‌شود و نباید برای منطق کلاینت استفاده شود.

## 5. صفحه‌بندی، فیلتر، مرتب‌سازی

- پیش‌فرض: **cursor-based** (`?limit=20&cursor=…`)، `limit` پیش‌فرض 20، حداکثر 50 (admin تا 100).
- پنل مدیریت: `?page=1&page_size=25` + `meta.total` (اجازهٔ count).
- فیلتر: `?status=confirmed&category_id=…&created_from=2026-11-01T00:00:00Z`.
- مرتب‌سازی: `?sort=-created_at,price_toman` (پیشوند `-` نزولی). فقط فیلدهای مجاز (whitelist).
- جستجوی متنی: `?q=…`.

## 6. کدهای وضعیت HTTP

| کد | کاربرد |
|---|---|
| 200/201/204 | موفق / ایجاد شد / بدون محتوا |
| 202 | پذیرفته شد (پردازش ناهمگام) |
| 400 | درخواست نامعتبر ساختاری (`bad_request`, `validation_error`) |
| 401 | احراز هویت نشده/توکن منقضی (`unauthenticated`, `token_expired`) |
| 403 | عدم دسترسی (`permission_denied`, `account_restricted`) |
| 404 | یافت نشد (`not_found`) |
| 409 | تعارض وضعیت/همزمانی (`conflict`, `slot_unavailable`, `version_conflict`) |
| 410 | منقضی (`otp_expired`, `hold_expired`) |
| 413/415 | حجم/نوع فایل نامجاز |
| 422 | قاعدهٔ کسب‌وکار یا Idempotency ناسازگار (`idempotency_key_reuse`, `business_rule_violation`) |
| 429 | محدودیت نرخ (`rate_limited`) |
| 5xx | خطای سرور (`internal_error`, `service_unavailable`) |

### کاتالوگ کدهای خطا (نمونه)
`validation_error`, `invalid_phone`, `otp_invalid`, `otp_expired`, `otp_locked`, `rate_limited`, `unauthenticated`, `token_expired`, `permission_denied`, `account_restricted`, `not_found`, `conflict`, `slot_unavailable`, `hold_expired`, `idempotency_key_required`, `idempotency_key_reuse`, `insufficient_balance`, `payment_failed`, `refund_not_allowed`, `expert_not_verified`, `consultation_state_invalid`, `file_type_not_allowed`, `file_too_large`, `review_not_allowed`, `already_reviewed`, `self_action_not_allowed`.

## 7. Idempotency

- کلاینت برای هر «قصد» یک UUID تولید و با هر تلاش مجدد همان را می‌فرستد.
- سرور (`common_idempotency_keys`): کلید جدید ⇒ اجرا و ذخیرهٔ پاسخ؛ کلید تکراری با بدنهٔ یکسان ⇒ بازگرداندن پاسخ ذخیره‌شده (هدر `Idempotent-Replayed: true`)؛ بدنهٔ متفاوت ⇒ `422 idempotency_key_reuse`؛ درخواست در حال اجرا ⇒ `409 conflict` با `Retry-After`.
- مدت نگهداری: حداقل ۲۴ ساعت.
- **رفتار پیاده‌سازی‌شده (Phase 01، `apps/common`):** هدر باید UUIDv4 باشد (نبود ⇒ `400 idempotency_key_required`، نامعتبر ⇒ `400 validation_error`)؛ اثر کسب‌وکار و ذخیرهٔ پاسخ در یک تراکنش commit می‌شوند؛ پاسخ بازپخش‌شده هدر `Idempotent-Replayed: true` دارد؛ همان کلید با متد/مسیر/query/بدنهٔ دیگر (اثرانگشت SHA-256 با JSON متعارف‌شده؛ ترتیب کلیدها بی‌اثر) ⇒ `422 idempotency_key_reuse`؛ پس از انقضای نگهداری، کلید قابل استفادهٔ مجدد است؛ هم‌زمانی با درخواست در حال اجرا ⇒ `409 conflict` + `Retry-After`؛ اگر handler با خطا تمام شود کلید آزاد می‌شود (تلاش مجدد مجاز)؛ اجارهٔ درخواست رهاشده پس از انقضا قابل بازیابی است.

## 8. محدودیت نرخ (پیشنهادی)

| مسیر | محدودیت |
|---|---|
| `POST /auth/otp/request` | ۳ در ۱۰ دقیقه برای هر شماره، ۱۰ در ساعت برای هر IP |
| `POST /auth/otp/verify` | ۵ تلاش برای هر challenge |
| عمومی احراز‌شده | ۶۰/دقیقه برای هر کاربر (قابل تنظیم) |
| جستجو | ۳۰/دقیقه برای هر کاربر/IP |
| ارسال پیام | ۳۰/دقیقه برای هر گفتگو |

## 9. نمونه endpointها

> علامت 🔒 = نیازمند ورود؛ `perm:` = مجوز RBAC. برچسب فاز: 🟢 = MVP (D-18)؛ 🔜 = پس از MVP (طراحی آینده؛ در MVP پیاده‌سازی نمی‌شود).

### 9.1 Auth 🟢
| متد و مسیر | توضیح |
|---|---|
| `POST /api/v1/auth/otp/request` | درخواست OTP |
| `POST /api/v1/auth/otp/verify` | تأیید OTP و دریافت توکن‌ها |
| `POST /api/v1/auth/token/refresh` | چرخش refresh token |
| 🔒 `POST /api/v1/auth/logout` | خروج از نشست جاری |
| 🔒 `GET /api/v1/auth/sessions` / `DELETE /api/v1/auth/sessions/{id}` | فهرست/ابطال نشست‌ها |

```http
POST /api/v1/auth/otp/request
{ "phone": "+989121234567", "purpose": "login" }
→ 202 { "data": { "challenge_id": "…", "expires_in": 120, "resend_after": 60 } }

POST /api/v1/auth/otp/verify
{ "challenge_id": "…", "code": "123456", "device": { "platform": "android", "name": "Pixel 7" } }
→ 200 { "data": { "access_token": "…", "refresh_token": "…", "expires_in": 900,
        "user": { "id": "…", "is_new": true, "roles": ["client"] } } }
```

### 9.2 کاربران و پروفایل 🟢
- 🔒 `GET /api/v1/me` · `PATCH /api/v1/me` — **پیاده‌شده در M2.6.** احراز Bearer الزامی؛ فقط رکورد کاربر جاری (شناسه از توکن، نه از ورودی). حساب `suspended/banned/deactivated` ⇒ `403 account_restricted`.
  - پاسخ `{"data": {id, display_name, first_name, last_name, bio, locale, timezone, country_code, phone_verified, roles, created_at}}` (فهرست بسته؛ بدون شمارهٔ خام، وضعیت، `is_staff`؛ P-26).
  - `PATCH`: فقط `display_name, first_name, last_name, bio, locale, timezone` (P-27)؛ فیلد ناشناخته/فقط‌خواندنی ⇒ `400 validation_error` با `details[].field` و هیچ تغییری؛ بدنهٔ خالی/غیرشیء ⇒ `400`؛ مقدار غیرمتنی، کاراکتر کنترلی، طول بیش از حد، `locale`/`timezone` نامعتبر ⇒ `400`؛ `null`/رشتهٔ خالی فیلدهای اختیاری را پاک می‌کند؛ پاسخ `200` با پروفایل به‌روز.
  - سقف بدنه ۱۶KiB با خواندن واقعی stream اعمال می‌شود ⇒ `413 payload_too_large`. درخواست بدون `Content-Length` (از جمله chunked) در WSGI پشتیبانی نمی‌شود و بدنه parse نمی‌شود ⇒ `400`؛ همیشه `Content-Length` بفرستید.
- 🔒 `DELETE /api/v1/me` (درخواست غیرفعال‌سازی) — **پیاده نشده (M2.6)؛ قرارداد نیازمند تصمیم (P-28)؛ فعلاً `405`.**
- 🔜 `GET/PUT /api/v1/me/notification-preferences` (پس از MVP؛ همراه Push/SMS؛ D-21)
- 🔜 `POST /api/v1/me/devices` (ثبت push token؛ پس از MVP؛ D-21)

### 9.3 متخصصان و جستجو 🟢
- `GET /api/v1/experts?q=&category_id=&consultation_type=&price_max_toman=&language=&available_from=&sort=next_available`
  (در MVP `consultation_type` فقط `text`؛ `sort`: `price_toman`, `-price_toman`, `next_available`. 🔜 پس از MVP: `min_rating` و `sort=-rating_avg`؛ OQ-06)
- `GET /api/v1/experts/{slug_or_id}` (فقط `verified` و `is_listed`)
- `GET /api/v1/experts/{id}/availability?from=…&to=…`
- 🔜 `GET /api/v1/experts/{id}/reviews` (پس از MVP؛ OQ-06)
- 🔒 `POST /api/v1/expert-applications` (شروع متخصص‌شدن) · `PATCH /api/v1/me/expert-profile`
- 🔒 `PUT /api/v1/me/expert-profile/services` · `…/experiences` · `…/educations` · `…/portfolio`
- `GET /api/v1/categories?parent_id=` · `GET /api/v1/categories/tree`

```json
GET /api/v1/experts?q=مشاوره+مالیاتی&sort=next_available&limit=2
→ 200 { "data": [
  { "id": "…", "slug": "dr-example", "headline": "مشاور مالیاتی",
    "verification_status": "verified",
    "services": [ { "consultation_type": "text", "duration_minutes": 30,
                    "price_toman": 150000 } ],
    "next_available_at": "2026-11-20T06:30:00Z" } ],
  "meta": { "next_cursor": "…", "has_more": true, "limit": 2 } }
```

### 9.4 مدارک و تأیید تخصص 🟢
- 🔒 `POST /api/v1/files/presign` (درخواست آپلود؛ `purpose=credential` ⇒ bucket خصوصی)
- 🔒 `POST /api/v1/files/{id}/complete`
- 🔒 `POST /api/v1/me/credentials` · `GET /api/v1/me/credentials` · `DELETE /api/v1/me/credentials/{id}`
- 🔒 `POST /api/v1/me/verification-requests` · `POST /api/v1/me/verification-requests/{id}/submit`
- 🔒 `GET /api/v1/me/credentials/{id}/file-url` ⇒ URL امضاشدهٔ کوتاه‌مدت (۶۰ ثانیه)، فقط مالک
- admin: `GET /api/v1/admin/verification-requests?status=submitted` (perm: `documents.verification.read`)
- admin: `POST /api/v1/admin/verification-requests/{id}/decision` با `{ "decision": "approved|rejected|needs_info", "reason": "…" }` (perm: `documents.verification.decide`) — audit اجباری.
- admin: `GET /api/v1/admin/credentials/{id}/file-url` (perm: `documents.credential.view`، audit اجباری).

### 9.5 رزرو و مشاوره 🟢 (قرارداد پرداخت در فاز 05؛ اجرای مالی در فاز 06)
- 🔒 `POST /api/v1/bookings` (**Idempotency-Key اجباری**)
```json
POST /api/v1/bookings
Idempotency-Key: 3f0c…
{ "expert_id": "…", "service_id": "…", "starts_at": "2026-11-20T06:30:00Z" }
→ 201 { "data": { "id": "…", "status": "held", "hold_expires_at": "2026-11-19T09:40:00Z",
         "order_id": "…", "price_toman": 150000 } }
→ 409 { "error": { "code": "slot_unavailable", … } }
```
- 🔒 `GET /api/v1/bookings` · `GET /api/v1/bookings/{id}` · `POST /api/v1/bookings/{id}/cancel`
- رزرو فقط با رویداد پرداخت موفق از `held` به `confirmed` می‌رود؛ هیچ endpointی برای تأیید دستی رزرو وجود ندارد (`ARCHITECTURE.md` §11).
- 🔒 `POST /api/v1/consultations` (چت فوری) · `GET /api/v1/consultations/{id}`
- 🔒 `POST /api/v1/consultations/{id}/accept` | `/decline` | `/complete` | `/dispute` (نقش و وضعیت کنترل می‌شود)
- 🔜 `POST /api/v1/consultations/{id}/call-token` (توکن اتاق تماس صوتی/تصویری؛ **خارج از MVP**، پس از تصمیم OQ-RTC)
- 🔒 `GET/PUT /api/v1/me/expert-profile/availability-rules`

### 9.6 پیام‌رسانی (چت متنی) 🟢
- 🔒 `GET /api/v1/conversations` · `GET /api/v1/conversations/{id}/messages?after_seq=&limit=`
- 🔒 `POST /api/v1/conversations/{id}/messages` با `{ "client_msg_id": "uuid", "kind": "text", "body": "…" }`
- 🔒 `POST /api/v1/conversations/{id}/read` با `{ "last_read_seq": 42 }`
- در MVP فقط `kind: "text"` (و پیام سیستمی) مجاز است؛ 🔜 پیوست تصویر/فایل/صوت پس از MVP.
- WebSocket `wss://…/ws/v1/chat?ticket=…`: رویدادها `message.new`, `message.delivered`, `message.read`, `typing`, `conversation.locked`؛ کلاینت پس از اتصال مجدد با `after_seq` همگام می‌شود.

### 9.7 پرداخت و کیف پول 🟢 (فاز 06)
- 🔒 `GET /api/v1/orders/{id}`
- مبالغ همهٔ endpointهای این بخش تومان صحیح‌اند (D-19). ریال هرگز در API دیده نمی‌شود.
- 🔒 `POST /api/v1/orders/{id}/pay` با `{ "method": "gateway|wallet" }` (**Idempotency-Key اجباری**) ⇒ برای gateway: `{ "redirect_url": "…" }`
- `GET /api/v1/payments/callback/{provider}` و `POST /api/v1/webhooks/payments/{provider}` (احراز با امضا/تأیید سرور-به-سرور؛ بدون JWT؛ idempotent بر اساس `event_id`)
- 🔒 `GET /api/v1/wallet` · `GET /api/v1/wallet/transactions`
- 🔒 `POST /api/v1/wallet/topups` (**Idempotency-Key**)
- 🔒 `POST /api/v1/wallet/withdrawals` (**Idempotency-Key**) · `GET /api/v1/wallet/withdrawals`
- 🔒 `GET/POST/DELETE /api/v1/wallet/bank-accounts`
- 🔒 `POST /api/v1/payments/{id}/refund-requests`
- admin: `POST /api/v1/admin/withdrawals/{id}/approve|reject` (perm: `finance.withdrawal.decide`)، `GET /api/v1/admin/ledger/entries?reference_type=&reference_id=` (perm: `finance.ledger.read`)

### 9.8 شبکه اجتماعی، انجمن، نظرات 🔜 پس از MVP (فاز 07؛ OQ-06، OQ-07)
- `GET /api/v1/feed` · 🔒 `POST /api/v1/posts` · `GET /api/v1/posts/{id}` · 🔒 `DELETE /api/v1/posts/{id}`
- 🔒 `PUT /api/v1/posts/{id}/like` · `DELETE …/like` · 🔒 `POST /api/v1/posts/{id}/comments`
- 🔒 `PUT /api/v1/users/{id}/follow` · `DELETE …/follow`
- `GET /api/v1/forums` · `GET /api/v1/forums/{id}/threads` · 🔒 `POST /api/v1/threads` · 🔒 `POST /api/v1/threads/{id}/answers` · 🔒 `PUT /api/v1/votes`
- 🔒 `POST /api/v1/consultations/{id}/review` (فقط پس از `completed`، یک‌بار؛ `already_reviewed` در صورت تکرار)
- 🔒 `POST /api/v1/reports` با `{ "target_type": "post", "target_id": "…", "reason_code": "spam" }`

### 9.9 آموزش، سازمان، پروژه 🔜 پس از MVP (فازهای 08 و 09؛ D-20)
- `GET /api/v1/courses` · 🔒 `POST /api/v1/courses/{id}/enroll` (Idempotency) · 🔒 `GET /api/v1/lessons/{id}/stream-url`
- `GET /api/v1/webinars` · 🔒 `POST /api/v1/webinars/{id}/register`
- 🔒 `POST /api/v1/organizations` · `…/members` · `…/invitations`
- `GET /api/v1/projects` · 🔒 `POST /api/v1/projects` (Idempotency) · 🔒 `POST /api/v1/projects/{id}/bids` (Idempotency)
- 🔒 `POST /api/v1/projects/{id}/bids/{bid_id}/accept` · `POST /api/v1/milestones/{id}/submit|accept|reject|dispute`

### 9.10 اعلان درون‌برنامه‌ای (🟢 MVP؛ D-21) و پشتیبانی (🔜؛ OQ-07)

در MVP فقط **Inbox درون‌برنامه‌ای** وجود دارد؛ **Push و SMS در MVP نیستند** و endpoint برای آن‌ها ساخته نمی‌شود (ثبت توکن Push و ترجیحات اعلان 🔜 در §9.2). اعلان‌های حیاتی رزرو و پرداخت با `level=critical` در Inbox نمایش داده می‌شوند.

| متد و مسیر | توضیح |
|---|---|
| 🔒 `GET /api/v1/notifications?unread=&level=&kind=&limit=&cursor=` | فهرست Inbox کاربر، جدیدترین اول (cursor)؛ فقط اعلان‌های خود کاربر |
| 🔒 `GET /api/v1/notifications/unread-count` | `{ "data": { "unread_count": 3, "critical_unread_count": 1 } }` برای نشان (badge) |
| 🔒 `POST /api/v1/notifications/{id}/read` | علامت‌گذاری خوانده‌شده؛ Idempotent (`read_at` فقط یک‌بار مقدار می‌گیرد) |
| 🔒 `POST /api/v1/notifications/read-all` | خوانده‌شدن همهٔ اعلان‌ها (با `before` اختیاری، UTC) |

شیء اعلان:
```json
{ "id": "…", "kind": "booking.confirmed", "level": "critical",
  "title": "رزرو شما تأیید شد", "body": "…",
  "data": { "reference_type": "booking", "reference_id": "…" },
  "created_at": "2026-11-19T09:30:00Z", "read_at": null }
```
- `kind` (نوع)، `created_at` (زمان ایجاد، UTC) و `read_at` (وضعیت خوانده‌شدن؛ `null` = خوانده‌نشده) همیشه در پاسخ‌اند.
- تحویل در MVP به‌صورت دریافت از سرور (pull) است: هنگام ورود به برنامه/بازگشت به foreground و با `unread-count`. ارسال لحظه‌ای از طریق WebSocket اختیاری و غیرالزامی است.
- اعلان‌ها توسط رویدادهای دامنه (`booking.confirmed`, `payment.succeeded` و ...) ساخته می‌شوند، نه توسط کلاینت؛ هیچ endpoint ایجاد اعلان وجود ندارد.

🔜 پشتیبانی: `POST /api/v1/support/tickets` · `GET …` · `POST /api/v1/support/tickets/{id}/messages` (پس از MVP؛ OQ-07).

### 9.11 مدیریت (نمونه) 🟢 هسته / 🔜 نظارت
🟢 MVP (D-18): `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{id}/status`, `POST /api/v1/admin/users/{id}/roles`, `GET /api/v1/admin/experts`, `GET /api/v1/admin/consultations`, `POST /api/v1/admin/consultations/{id}/cancel`, `POST /api/v1/admin/consultations/{id}/dispute-resolution` (perm: `consultations.dispute.resolve`؛ FR-ADM-06)، `GET /api/v1/admin/audit-events`, `GET/POST /api/v1/admin/categories`, `GET /api/v1/admin/reports/finance` (مبالغ تومان) به‌علاوهٔ endpointهای تأیید مدارک (§9.4) و مالی (§9.7).
🔜 پس از MVP: `GET /api/v1/admin/moderation/cases`, `POST /api/v1/admin/moderation/cases/{id}/actions` و endpointهای مدیریت اجتماعی/آموزش/پروژه.
هر endpoint ادمین یک مجوز مشخص دارد؛ تغییرات مدیریتی در `audit_events` ثبت می‌شوند.

### 9.12 سلامت و متادیتا 🟢
`GET /api/v1/health/live` ⇒ `200 {"data":{"status":"ok"}}`؛ `GET /api/v1/health/ready` ⇒ `200 {"data":{"status":"ready"}}` یا `503` با پوشش خطا (`service_unavailable`، `details[].field` ∈ `database|redis`) (بدون احراز؛ بدون افشای جزئیات اتصال)؛ هر پاسخ `X-Request-ID` دارد (ورودی معتبر `[A-Za-z0-9._-]{8,64}` حفظ، در غیر این‌صورت UUIDv4 جدید). `GET /api/v1/schema/` و `/api/v1/docs/` در dev/test فعال‌اند و در prod تا Phase 02 (احراز) ممنوع‌اند. هر view بدون `permission_classes` صریح پیش‌فرض `DenyAll` است. `GET /api/v1/meta/app-config` (حداقل نسخهٔ اپ، پرچم‌های ویژگی).

## 10. فایل‌ها

در MVP مقدارهای مجاز `purpose`: `avatar`, `credential`, `portfolio`؛ مقدارهای `post_media`, `message_attachment`, `course_video`, `ticket_attachment` 🔜 پس از MVP.

آپلود مستقیم با presigned POST (حداکثر حجم و نوع MIME در شرایط امضا). پس از آپلود، `POST /files/{id}/complete` اندازه/هش را بررسی و وضعیت را `ready` می‌کند (و اسکن در صورت فعال‌بودن). فایل خصوصی هرگز URL عمومی ندارد.

## 11. قواعد سازگاری رو به عقب

افزودن فیلد اختیاری/endpoint جدید = سازگار. حذف/تغییر نوع/معنی فیلد = ناسازگار ⇒ نسخهٔ جدید. کلاینت باید فیلدهای ناشناخته را نادیده بگیرد. مقادیر enum جدید ممکن است اضافه شوند؛ کلاینت باید حالت «ناشناخته» را تحمل کند.

## 12. چک‌لیست هر endpoint جدید

1. مجوز RBAC + بررسی مالکیت  2. اعتبارسنجی ورودی  3. Idempotency (در صورت اثر مالی/رزرو)  4. محدودیت نرخ  5. audit (در صورت حساس‌بودن)  6. تست‌های واحد/API/امنیت  7. مستندسازی در OpenAPI با نمونه  8. بررسی لاگ بدون داده‌ی حساس.
