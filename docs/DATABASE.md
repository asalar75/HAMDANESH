# DATABASE — طراحی پایگاه داده (PostgreSQL)

نسخه: 0.3 (اصلاح طبق D-18 تا D-23) · طراحی منطقی/فیزیکی قابل پیاده‌سازی؛ این سند طراحی است. در Phase 01 (شاخهٔ `hamdanesh-phase-01`، در انتظار بازبینی مالک) فقط جدول‌های `common` (`common_idempotency_keys`, `common_outbox_events`) و extensionها با Django Migrations پیاده شده‌اند؛ بقیهٔ جدول‌ها هنوز پیاده نشده‌اند. مهاجرت‌ها از Phase 01 به بعد با Django Migrations پیاده می‌شوند.

> طراحی کامل بلندمدت حفظ شده است، اما **در MVP فقط جدول‌های ماژول‌های MVP ساخته می‌شوند** (جدول «نقشهٔ MVP» در §0.1). بخش‌های دارای برچسب 🔜 «پس از MVP» طراحی آینده‌اند و در مهاجرت‌های فازهای 01 تا 06 ایجاد نمی‌شوند.

> **ستون `currency` (D-23 + OQ-09):** با تصمیم مالک (D-23) ستون `currency` **موقتاً از مدل ۱۱ جدول MVP حذف شده است** (`experts_services`, `booking_bookings`, `consultations_consultations`, `payments_orders`, `payments_payments`, `payments_refunds`, `payments_invoices`, `ledger_accounts`, `ledger_lines`, `wallet_wallets`, `wallet_withdrawal_requests`)؛ هیچ default، CHECK یا کد ارز جایگزین اضافه نشده است. واحد همهٔ مبالغ MVP تومان صحیح با پسوند `_toman` است (D-19). **۷ جدول آینده 🔜** (`subscriptions_plans`, `learning_courses`, `learning_webinars`, `organizations_services`, `projects_projects`, `projects_bids`, `projects_contracts`) همچنان `currency` دارند و تابع OQ-09 (باز) هستند؛ D-23 شامل آن‌ها نیست. `IRT` تأییدنشده است.

## 0. قراردادهای عمومی

| موضوع | قرارداد |
|---|---|
| نام جدول | `<module>_<entity_plural>` با `snake_case` (با `Meta.db_table` تنظیم شود). مثال: `identity_users` |
| کلید اصلی (**D-22**) | `id uuid PRIMARY KEY DEFAULT gen_random_uuid()` — **UUIDv4** (تابع داخلی PostgreSQL ≥ 13). در Django: `id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)`؛ هر دو روش UUIDv4 تولید می‌کنند و یکی از آن‌ها (نه ترکیب) در مدل پایه انتخاب می‌شود. شناسه‌های تولیدشده در کلاینت (`client_msg_id`, `Idempotency-Key`) نیز UUIDv4 توصیه می‌شوند |
| زمان | همه `timestamptz` به UTC. نام‌گذاری: `created_at`, `updated_at`, `*_at`. هیچ `timestamp` بدون منطقه |
| پول (**D-19**) | هر ستون مبلغ **عدد صحیح (`bigint`) به تومان** است و نامش **پسوند `_toman`** دارد (مثل `price_toman`, `amount_toman`, `cached_balance_toman`)؛ ستون مبلغ بدون این پسوند مجاز نیست (تست ساختاری مدل‌ها این را بررسی می‌کند). هرگز float و هرگز ریال. ستون `currency` در ۱۱ جدول MVP **حذف موقت** است (D-23)؛ در ۷ جدول آینده طبق OQ-09 معلق است و `IRT` تأییدنشده است (ISO 4217 فقط `IRR` دارد). تبدیل ریال/تومان فقط در Adapter درگاه (`ARCHITECTURE.md` §7.5) |
| Enum | `varchar` + `CHECK (col IN (...))` (و `TextChoices` در Django) نه enum بومی PG (مهاجرت ساده‌تر) |
| حذف نرم | `deleted_at timestamptz NULL` فقط برای داده‌های غیرمالی؛ جدول‌های مالی/audit هرگز حذف نمی‌شوند |
| FK | `ON DELETE RESTRICT` به‌صورت پیش‌فرض؛ `CASCADE` فقط برای فرزندان وابستهٔ کم‌اهمیت (صریحاً ذکر می‌شود) |
| همزمانی | ستون `version integer NOT NULL DEFAULT 1` برای قفل خوش‌بینانه در جدول‌های پرتغییر |
| JSONB | فقط برای فراداده/تنظیمات؛ فیلد قابل‌جستجو/محدودیت‌دار ستون مستقل می‌گیرد |
| داده حساس | رمزنگاری سطح فیلد (AES-GCM با کلید در KMS/محیط، نه در مخزن) برای: شمارهٔ مدارک، شبا. ستون `*_enc bytea` + `*_last4`/`*_hash` برای جستجو |
| شمارنده‌ها | شمارندهٔ denormalized (`like_count` …) فقط کش‌اند؛ منبع حقیقت جدول اصلی است |
| امضای جدول‌های فقط-افزودنی | `ledger_*`, `audit_events`, `security_events`, `*_status_history`: trigger برای ممنوعیت UPDATE/DELETE + `REVOKE UPDATE, DELETE` از نقش برنامه |

افزونه‌های لازم: `pgcrypto` (یا توابع داخلی)، `pg_trgm`، `btree_gist`، (فاز 10: `vector`).

نماد جدول‌ها: **NN** = NOT NULL. `PK`/`FK`/`UQ` استاندارد. «ایندکس‌ها» فهرست پیشنهادی‌اند.

### 0.1 نقشهٔ MVP (D-18، D-20)

| ماژول (بخش) | وضعیت | فاز ایجاد جدول‌ها | توضیح |
|---|---|---|---|
| common (§1) | **MVP** | 01 | Idempotency، outbox |
| identity (§2) | **MVP** | 02 | |
| rbac (§3) | **MVP** | 02 | نقش‌های `org_admin`, `moderator`, `support_agent` فقط تعریف آینده‌اند و در MVP seed نمی‌شوند |
| audit (§22) | **MVP** | 02 | |
| catalog (§4) | **MVP** | 03 | |
| experts (§5) | **MVP** | 03 | ستون‌های `rating_*` کش آینده‌اند؛ در MVP صفر و نمایش داده نمی‌شوند (OQ-06) |
| documents (§6) | **MVP** | 03 | |
| booking (§7) | **MVP** | 05 | `order_id` بدون FK تا فاز 06 |
| consultations (§8) | **MVP** | 05 | جدول `consultations_calls` 🔜 پس از MVP |
| messaging (§9) | **MVP** (متنی) | 05 | `messaging_receipts` اختیاری (P-08)؛ پیوست پس از MVP |
| notifications (§20) | **MVP: فقط Inbox درون‌برنامه‌ای** (D-21) | 05 | فقط `notifications_notifications`؛ `notifications_preferences` و `notifications_deliveries` 🔜 (Push/SMS پس از MVP) |
| payments (§10) | **MVP** | 06 | |
| ledger (§11) | **MVP** | 06 | |
| wallet (§12) | **MVP** | 06 | |
| search (§23) | **MVP** | 04 | فقط ستون‌ها/ایندکس‌های `experts_*` و `catalog_*` |
| subscriptions (§13) | 🔜 پس از MVP | — | |
| social (§14) | 🔜 پس از MVP (فاز 07) | — | |
| forums (§15) | 🔜 پس از MVP (فاز 07) | — | |
| reviews (§16) | 🔜 پس از MVP (فاز 07؛ OQ-06) | — | |
| learning (§17) | 🔜 پس از MVP (فاز 08) | — | |
| organizations (§18) | 🔜 پس از MVP (فاز 09) | — | |
| projects (§19) | 🔜 پس از MVP (فاز 09)؛ **D-20: جدول/API در MVP ساخته نمی‌شود** | — | زیرساخت مشترک موجود (`payments_orders.kind='project_milestone'`) فقط مقدار آینده است |
| moderation و support (§21) | 🔜 پس از MVP (OQ-07) | — | اختلاف مشاوره در MVP با `consultations_*` + ادمین رسیدگی می‌شود |
| ai (§23) | 🔜 پس از MVP (فاز 10) | — | |

---

## 1. ماژول common

### common_idempotency_keys
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| key | varchar(128) NN | مقدار هدر `Idempotency-Key` |
| user_id | uuid NULL FK identity_users | null برای درخواست‌های ناشناس |
| method | varchar(8) NN | |
| path | varchar(255) NN | مسیر نرمال‌شده |
| request_hash | char(64) NN | SHA-256 بدنه |
| status | varchar(16) NN | `in_progress`, `completed` |
| response_status | smallint NULL | |
| response_body | jsonb NULL | |
| resource_type / resource_id | varchar(64) / uuid NULL | |
| created_at | timestamptz NN | |
| expires_at | timestamptz NN | معمولاً +24h تا +7d |

UQ: `(user_id, method, path, key)` (با `NULLS NOT DISTINCT` یا COALESCE برای null). ایندکس: `expires_at` (پاک‌سازی). **پیاده‌سازی Phase 01:** `UniqueConstraint(nulls_distinct=False)`؛ `user_id` تا Phase 02 بدون FK (جدول identity وجود ندارد)؛ `expires_at` برای `in_progress` مهلت اجاره (پیش‌فرض ۳۰۰ ثانیه، بازیابی پس از crash) و برای `completed` مهلت نگهداری (پیش‌فرض ۸۶۴۰۰ ثانیه) است؛ CHECK روی `status`. مالکیت اجاره با مقدار دقیق `expires_at` (compare-and-swap) مشخص می‌شود؛ درخواستی که اجاره‌اش را از دست داده تراکنش handler را rollback می‌کند (`409`) و ردیف مالک جدید را تغییر یا حذف نمی‌کند.

### common_outbox_events
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| aggregate_type | varchar(64) NN | |
| aggregate_id | uuid NN | |
| event_type | varchar(96) NN | مثال `payment.succeeded` |
| payload | jsonb NN | |
| created_at | timestamptz NN | |
| published_at | timestamptz NULL | |
| attempts | integer NN default 0 | |
| status | varchar(16) NN default 'pending' | `pending`/`processing`/`published`/`failed` (CHECK) — افزودهٔ Phase 01 |

**سقف تلاش (P-18، مصوب):** `OUTBOX_MAX_ATTEMPTS` شامل crash worker هم هست؛ رخدادی که پس از آخرین تلاش مجاز lease‌اش منقضی شود در claim بعدی اتمیک `failed` می‌شود (خطای قبلی حفظ + `lease_expired_max_attempts`)، تحویل نمی‌شود و برای بررسی دستی باقی می‌ماند؛ حذف بی‌صدا نداریم.
| available_at | timestamptz NN | زمان ازسرگیری بعدی (backoff) — افزودهٔ Phase 01 |
| locked_until | timestamptz NULL | اجارهٔ claim؛ بازیابی ردیف‌های رهاشده — افزودهٔ Phase 01 |
| last_error | varchar(200) NN default '' | فقط نوع خطا، بدون payload/راز — افزودهٔ Phase 01 |
ایندکس: `(available_at) WHERE status IN ('pending','processing')`, `(created_at)`. (پیاده‌سازی Phase 01 به‌جای ایندکس `published_at IS NULL`؛ `published_at` همچنان ثبت می‌شود.) ارسال حداقل‌یک‌بار؛ مصرف‌کننده باید idempotent باشد؛ claim با `FOR UPDATE SKIP LOCKED`.

---

## 2. ماژول identity (هویت)

### identity_users
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| phone_e164 | varchar(16) NN UQ | شمارهٔ نرمال‌شده (مثلاً `+98912…`) |
| phone_verified_at | timestamptz NULL | |
| display_name | varchar(120) NULL | |
| first_name / last_name | varchar(80) NULL | |
| avatar_file_id | uuid NULL FK documents_files | |
| bio | text NULL | |
| locale | varchar(10) NN default 'fa' | |
| timezone | varchar(64) NN default 'Asia/Tehran' | IANA |
| country_code | char(2) NN default 'IR' | |
| status | varchar(16) NN | `active`, `suspended`, `banned`, `deactivated` |
| is_staff | boolean NN default false | دسترسی به پنل مدیریت |
| last_login_at | timestamptz NULL | |
| created_at / updated_at / deleted_at | timestamptz | |
CHECK: `status IN (...)`. ایندکس: `(status)`, `(created_at)`. شمارهٔ موبایل هرگز در لاگ ساده ثبت نشود.

### identity_otp_challenges
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| phone_e164 | varchar(16) NN | |
| purpose | varchar(16) NN | `login`, `change_phone`, `sensitive_action` |
| code_hash | char(64) NN | هش (HMAC) کد؛ هرگز متن ساده |
| attempts | smallint NN default 0 | |
| max_attempts | smallint NN default 5 | |
| expires_at | timestamptz NN | |
| consumed_at | timestamptz NULL | |
| request_ip | inet NULL | |
| device_fingerprint_hash | char(64) NULL | |
| created_at | timestamptz NN | |
ایندکس: `(phone_e164, created_at DESC)`, `(expires_at)`. محدودیت نرخ اصلی در Redis؛ این جدول برای حسابرسی.

### identity_sessions
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | شناسهٔ نشست (claim `sid`) |
| user_id | uuid NN FK | |
| refresh_token_hash | char(64) NN UQ | هش refresh token جاری |
| previous_refresh_hash | char(64) NULL | تشخیص استفادهٔ مجدد (reuse detection) |
| device_id | uuid NULL FK identity_devices | |
| ip | inet NULL | |
| user_agent | varchar(255) NULL | |
| created_at | timestamptz NN | |
| last_used_at | timestamptz NN | |
| expires_at | timestamptz NN | |
| revoked_at | timestamptz NULL | |
| revoke_reason | varchar(32) NULL | |
ایندکس: `(user_id) WHERE revoked_at IS NULL`, `(expires_at)`.
**پیاده‌سازی M2.3 (P-06):** `refresh_token_hash` = SHA-256 توکن opaque جاری (هرگز خود توکن)؛ `device_id` فعلاً بدون FK (جدول `identity_devices` پیاده نشده)؛ `expires_at` طول عمر مطلق نشست است و چرخش آن را تمدید نمی‌کند؛ `revoke_reason` مقادیر: `logout`، `revoked_by_user`، `refresh_reuse`، `account_restricted`. چون `previous_refresh_hash` فقط یک نسل قبل را نگه می‌دارد و replay توکن‌های قدیمی‌تر را تشخیص نمی‌دهد، جدول زیر افزوده شد.

### identity_refresh_token_history (افزودهٔ M2.3؛ تحلیل P-06)
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| session_id | uuid NN FK identity_sessions (ON DELETE CASCADE) | |
| token_hash | char(64) NN UQ | SHA-256 توکن مصرف‌شده (هرگز توکن خام) |
| consumed_at | timestamptz NN | |
ایندکس: `(session_id)`. هر rotation یک ردیف می‌افزاید؛ ارائهٔ توکنی که جاری نیست ولی در این جدول است = replay ⇒ ابطال نشست (`revoke_reason='refresh_reuse'`). پاک‌سازی ردیف‌ها همراه حذف نشست‌های منقضی در کار نگهداری آینده است.

### identity_devices
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN FK | |
| platform | varchar(8) NN | `android`, `ios` |
| device_name | varchar(120) NULL | |
| push_token | text NULL | 🔜 پس از MVP (D-21)؛ در MVP ایجاد/پر نمی‌شود |
| push_provider | varchar(16) NULL | 🔜 پس از MVP (D-21؛ OQ-PUSH) |
| app_version | varchar(32) NULL | |
| last_seen_at | timestamptz NN | |
| created_at / revoked_at | timestamptz | |
UQ: `(user_id, push_token)` where push_token not null — 🔜 همراه ستون `push_token`.

### identity_consents
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN FK | |
| document_type | varchar(32) NN | `terms`, `privacy`, `consultation_disclaimer` |
| document_version | varchar(16) NN | |
| accepted_at | timestamptz NN | |
| ip | inet NULL | |
UQ: `(user_id, document_type, document_version)`.

---

## 3. ماژول rbac (نقش‌ها)

### rbac_roles
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| code | varchar(48) NN UQ | `client`, `expert`, `org_admin`, `moderator`, `verifier`, `support_agent`, `finance_admin`, `super_admin` |
| name | varchar(120) NN | |
| scope | varchar(16) NN | `platform`, `organization` |
| is_system | boolean NN default true | نقش سیستمی حذف‌شدنی نیست |
| created_at | timestamptz NN | |

### rbac_permissions
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| code | varchar(96) NN UQ | قالب `<module>.<resource>.<action>` مثل `documents.credential.review` |
| description | varchar(255) NULL | |

### rbac_role_permissions
`role_id uuid FK`, `permission_id uuid FK`, PK `(role_id, permission_id)`.

### rbac_user_roles
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN FK | |
| role_id | uuid NN FK | |
| organization_id | uuid NULL FK organizations_organizations | برای نقش‌های سازمانی |
| granted_by | uuid NULL FK identity_users | |
| granted_at | timestamptz NN | |
| revoked_at | timestamptz NULL | |
UQ: `(user_id, role_id, COALESCE(organization_id, '00000000-0000-0000-0000-000000000000')) WHERE revoked_at IS NULL`. ایندکس: `(user_id)`.

**پیاده‌سازی M2.4 (`apps/rbac`):** جدول‌ها و constraintها مطابق بالا ساخته شد (migration `rbac.0001`، reversible؛ PK مرکب `rbac_role_permissions` با `CompositePrimaryKey`؛ UQ جزئی `uq_rbac_user_role_active` با `COALESCE`؛ CHECK روی `scope` و CHECK `revoked_at >= granted_at`). **انحراف مستند:** `organization_id` ستون `uuid NULL` **بدون FK** است، چون `organizations_organizations` هنوز وجود ندارد و ساخت آن در M2.4 ممنوع است؛ FK پس از ایجاد ماژول سازمان‌ها اضافه می‌شود (P-25). `granted_by` NULL یعنی انتساب سیستمی صریح و لاگ‌شده (هرگز شناسهٔ ساختگی). لغو فقط با `revoked_at`؛ هیچ ردیفی حذف نمی‌شود (FKها `PROTECT`). Seed: `python manage.py seed_rbac` (یا `services.seed.seed_catalog()`)؛ idempotent و اتمیک، فقط ردیف مفقود می‌سازد و ردیف موجود را تغییر/حذف نمی‌کند؛ کاربر یا انتساب به کاربر نمی‌سازد. نقش‌های seedشده: `client`، `expert`، `verifier`، `finance_admin`، `super_admin` (همه `platform`)؛ `org_admin`، `moderator`، `support_agent` عمداً seed نمی‌شوند. مجوزهای seedشده: `rbac.role.read|grant|revoke`؛ طبق P-24 (مصوب) **فقط `super_admin`** این سه مجوز را دارد؛ هیچ نقش دیگری grant ندارد. **نقش پیش‌فرض (P-23):** هر login برای کاربر غیرمحدود `client` را (فقط اگر هرگز ردیف `client` نداشته) با `granted_by` NULL اعطا می‌کند.

### rbac_role_change_requests (افزودهٔ M2.4؛ کنترل دونفره P-24)
`id uuid PK`، `action` (`grant`|`revoke`)، `target_user_id FK`، `role_id FK`، `requested_by_id FK`، `approved_by_id FK NULL`، `status` (`pending`|`executed`|`expired`)، `requested_at`، `expires_at`، `decided_at NULL`. CHECKها: requester≠target؛ approver (اگر هست) ≠ requester و ≠ target؛ `pending`/`expired` ⇒ approver NULL و `executed` ⇒ approver غیرتهی. `expired` وضعیت تاریخی است: درخواست `pending` که TTL آن گذشته هنگام ساخت درخواست تازهٔ همان target/role/action اتمیک به `expired` می‌رود (قید یکتایی آزاد می‌شود و درخواست قدیمی هرگز approve نمی‌شود). UQ جزئی `(target_user_id, role_id, action) WHERE status='pending'`. ردیف‌ها حذف نمی‌شوند (migrationهای `rbac.0002` و `rbac.0003`).

---

## 4. ماژول catalog (دسته‌بندی)

### catalog_categories
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| parent_id | uuid NULL FK self | |
| slug | varchar(96) NN UQ | |
| name_fa | varchar(120) NN | |
| name_en | varchar(120) NULL | |
| path | text NN | مسیر مادی `slug/slug/…` برای زیردرخت |
| depth | smallint NN | |
| sort_order | integer NN default 0 | |
| is_regulated | boolean NN default false | حوزهٔ مقررات‌گذاری‌شده (پزشکی، حقوق، روان‌شناسی …) |
| regulation_note | text NULL | یادداشت داخلی؛ بدون ادعای قانونی قطعی |
| disclaimer_key | varchar(64) NULL | کلید متن هشدار |
| icon_file_id | uuid NULL | |
| is_active | boolean NN default true | |
| created_at / updated_at | timestamptz | |
ایندکس: `(parent_id, sort_order)`, `(path text_pattern_ops)`, `(is_active)`.

### catalog_category_required_documents
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| category_id | uuid NN FK | |
| document_kind | varchar(24) NN | نوع مدرک الزامی برای تأیید در این حوزه |
| is_mandatory | boolean NN default true | |
| note | text NULL | |
UQ: `(category_id, document_kind)`. محتوای واقعی پس از بررسی حقوقی پر می‌شود (OQ-LEGAL).

### catalog_tags
`id uuid PK`, `slug varchar(64) UQ`, `name varchar(80) NN`, `usage_count integer default 0`.

---

## 5. ماژول experts (متخصصان)

### experts_profiles
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN UQ FK identity_users | |
| slug | varchar(96) NN UQ | |
| headline | varchar(160) NN | |
| about | text NULL | |
| years_of_experience | smallint NULL CHECK (0..80) | |
| languages | text[] NN default '{fa}' | |
| verification_status | varchar(16) NN | `unverified`, `pending`, `verified`, `suspended`, `revoked` |
| verified_at | timestamptz NULL | |
| is_listed | boolean NN default false | نمایش در جستجو؛ فقط وقتی `verified` |
| accepts_text / accepts_audio / accepts_video | boolean NN | در MVP فقط `accepts_text` فعال می‌شود؛ دو ستون دیگر 🔜 (تماس صوتی/تصویری خارج از D-18) |
| rating_avg | numeric(3,2) NN default 0 | کش از reviews |
| rating_count | integer NN default 0 | |
| completed_consultations | integer NN default 0 | |
| search_vector | tsvector NULL | |
| created_at / updated_at / deleted_at | timestamptz | |
CHECK: `is_listed = false OR verification_status = 'verified'`. ایندکس: GIN `search_vector`, GIN trgm روی `headline`, `(verification_status, is_listed)`, `(rating_avg DESC)`.

### experts_expert_categories
| فیلد | نوع | توضیح |
|---|---|---|
| expert_id | uuid FK | |
| category_id | uuid FK | |
| is_primary | boolean NN default false | |
| verification_status | varchar(16) NN | تأیید به‌ازای حوزه |
| verified_at | timestamptz NULL | |
PK `(expert_id, category_id)`. UQ جزئی: یک `is_primary` برای هر متخصص. ایندکس: `(category_id, verification_status)`.

### experts_services
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| expert_id | uuid NN FK | |
| category_id | uuid NULL FK | |
| consultation_type | varchar(8) NN | `text`, `audio`, `video`؛ **در MVP فقط `text`** (CHECK؛ `audio`/`video` 🔜 خارج از D-18) |
| duration_minutes | smallint NN CHECK (>0) | |
| price_toman | bigint NN CHECK (>=0) | |
| is_active | boolean NN default true | |
| created_at / updated_at | timestamptz | |
UQ: `(expert_id, consultation_type, duration_minutes, category_id)`.

### experts_experiences
`id uuid PK`, `expert_id FK NN`, `title varchar(160) NN`, `organization_name varchar(160) NULL`, `description text NULL`, `start_date date NN`, `end_date date NULL` (CHECK `end_date >= start_date`), `sort_order int`, timestamps. ایندکس: `(expert_id)`.

### experts_educations
`id uuid PK`, `expert_id FK NN`, `degree varchar(120) NN`, `field varchar(120) NULL`, `institution varchar(160) NN`, `start_year smallint`, `end_year smallint NULL`, timestamps.

### experts_portfolio_items
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| expert_id | uuid NN FK | |
| title | varchar(160) NN | |
| description | text NULL | |
| url | varchar(500) NULL | |
| file_id | uuid NULL FK documents_files | |
| visibility | varchar(10) NN default 'public' | `public`, `private` |
| sort_order | integer NN default 0 | |
| created_at / updated_at / deleted_at | timestamptz | |

---

## 6. ماژول documents (مدارک و فایل‌ها)

### documents_files
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| owner_id | uuid NN FK identity_users | |
| bucket | varchar(16) NN | `private`, `public` |
| object_key | varchar(512) NN UQ | کلید غیرقابل‌حدس (UUID-based) |
| original_name | varchar(255) NULL | |
| content_type | varchar(100) NN | بررسی‌شده با محتوا، نه فقط پسوند |
| size_bytes | bigint NN CHECK (>0) | |
| sha256 | char(64) NN | |
| status | varchar(12) NN | `pending`, `ready`, `rejected`, `deleted` |
| scan_status | varchar(12) NN default 'pending' | `pending`, `clean`, `infected`, `skipped` |
| purpose | varchar(32) NN | `avatar`, `credential`, `portfolio`, `post_media`, `message_attachment`, `course_video`, `ticket_attachment` … |
| created_at | timestamptz NN | |
| deleted_at | timestamptz NULL | |
ایندکس: `(owner_id, purpose)`, `(sha256)`. CHECK: `purpose IN ('credential') → bucket='private'` (به‌صورت constraint یا اعتبارسنجی service).

### documents_credentials
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN FK | مالک |
| expert_id | uuid NULL FK experts_profiles | |
| kind | varchar(24) NN | `identity`, `license`, `degree`, `certificate`, `membership`, `other` |
| title | varchar(160) NN | |
| issuer | varchar(160) NULL | |
| number_enc | bytea NULL | شمارهٔ مدرک/پروانه (رمزنگاری‌شده) |
| number_last4 | varchar(4) NULL | |
| issued_at / expires_at | date NULL | CHECK `expires_at >= issued_at` |
| file_id | uuid NN FK documents_files | همیشه bucket خصوصی |
| status | varchar(16) NN | `uploaded`, `under_review`, `accepted`, `rejected`, `expired` |
| reviewed_by | uuid NULL FK identity_users | |
| reviewed_at | timestamptz NULL | |
| review_note | text NULL | |
| created_at / updated_at | timestamptz | |
ایندکس: `(user_id)`, `(expert_id, kind)`, `(status)`, `(expires_at) WHERE status='accepted'`.

### documents_verification_requests
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| expert_id | uuid NN FK | |
| category_id | uuid NULL FK | حوزهٔ مورد درخواست |
| status | varchar(16) NN | `draft`, `submitted`, `in_review`, `needs_info`, `approved`, `rejected` |
| assigned_to | uuid NULL FK identity_users | Verifier |
| submitted_at / decided_at | timestamptz NULL | |
| decision_reason | text NULL | |
| created_at / updated_at | timestamptz | |
UQ جزئی: یک درخواست باز (`status NOT IN ('approved','rejected')`) برای `(expert_id, category_id)`. ایندکس: `(status, submitted_at)`, `(assigned_to, status)`.

### documents_verification_request_items
`request_id FK`, `credential_id FK`, PK `(request_id, credential_id)`.

### documents_verification_status_history  (فقط-افزودنی)
`id`, `request_id FK`, `from_status`, `to_status`, `actor_id FK`, `note text`, `created_at`. ایندکس: `(request_id, created_at)`.

---

## 7. ماژول booking (رزرو)

### booking_availability_rules
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| expert_id | uuid NN FK | |
| weekday | smallint NN CHECK (0..6) | 0=شنبه (قرارداد پروژه؛ در API مستند شود) |
| start_time / end_time | time NN | به وقت `timezone` همین ردیف؛ CHECK `end_time > start_time` |
| timezone | varchar(64) NN default 'Asia/Tehran' | |
| consultation_type | varchar(8) NULL | null = همهٔ انواع |
| slot_minutes | smallint NN default 30 | |
| valid_from / valid_to | date NULL | |
| is_active | boolean NN default true | |
ایندکس: `(expert_id, weekday)`.

### booking_availability_exceptions
`id`, `expert_id FK`, `starts_at timestamptz NN`, `ends_at timestamptz NN` (CHECK `ends_at > starts_at`), `kind varchar(12)` (`blocked`, `extra`), `reason varchar(160)`. ایندکس: GiST روی `tstzrange(starts_at, ends_at)` + `expert_id`.

### booking_cancellation_policies
`id`, `expert_id NULL` (null=پیش‌فرض پلتفرم), `free_cancel_hours_before smallint NN`, `late_refund_percent smallint NN CHECK (0..100)`, `is_active`, timestamps.

### booking_bookings
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| client_id | uuid NN FK identity_users | |
| expert_id | uuid NN FK experts_profiles | |
| service_id | uuid NN FK experts_services | |
| starts_at / ends_at | timestamptz NN | UTC؛ CHECK `ends_at > starts_at` |
| time_range | tstzrange GENERATED | `tstzrange(starts_at, ends_at, '[)')` |
| status | varchar(12) NN | `held`, `confirmed`, `completed`, `cancelled`, `no_show`, `expired` |
| hold_expires_at | timestamptz NULL | برای `held` |
| price_toman | bigint NN | قیمت در لحظهٔ رزرو (snapshot) |
| order_id | uuid NULL | شناسهٔ سفارش پرداخت. فاز 05: **بدون FK**؛ FK به `payments_orders` در فاز 06 افزوده می‌شود (P-17؛ `ARCHITECTURE.md` §11) |
| idempotency_key | varchar(128) NN | |
| cancelled_at / cancelled_by / cancel_reason | … | |
| version | integer NN default 1 | |
| created_at / updated_at | timestamptz | |
**محدودیت ضد-رزرو همزمان:** `EXCLUDE USING gist (expert_id WITH =, time_range WITH &&) WHERE (status IN ('held','confirmed'))` (نیازمند `btree_gist`). UQ: `(client_id, idempotency_key)`. ایندکس: `(client_id, starts_at DESC)`, `(expert_id, starts_at)`, `(status, hold_expires_at) WHERE status='held'`.

### booking_status_history  (فقط-افزودنی)
`id`, `booking_id FK`, `from_status`, `to_status`, `actor_id NULL`, `reason`, `created_at`.

---

## 8. ماژول consultations (مشاوره)

### consultations_consultations
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| client_id | uuid NN FK | |
| expert_id | uuid NN FK | |
| category_id | uuid NULL FK | |
| service_id | uuid NULL FK | |
| booking_id | uuid NULL UQ FK booking_bookings | چت فوری ممکن است رزرو نداشته باشد |
| type | varchar(8) NN | `text`, `audio`, `video`؛ در MVP فقط `text` |
| status | varchar(16) NN | `requested`, `accepted`, `paid`, `in_progress`, `completed`, `cancelled`, `expired`, `disputed` |
| topic | varchar(200) NULL | |
| client_note | text NULL | |
| price_toman | bigint NN | snapshot |
| commission_toman | bigint NULL | پس از تکمیل محاسبه می‌شود |
| order_id | uuid NULL | شناسهٔ سفارش پرداخت. فاز 05: **بدون FK**؛ FK به `payments_orders` در فاز 06 افزوده می‌شود (P-17؛ `ARCHITECTURE.md` §11) |
| accepted_at / started_at / ended_at / completed_at | timestamptz NULL | |
| dispute_window_ends_at | timestamptz NULL | |
| created_at / updated_at | timestamptz | |
CHECK: `client_id <> expert_user_id` از طریق service (خود-مشاوره ممنوع). ایندکس: `(client_id, created_at DESC)`, `(expert_id, status)`, `(status, created_at)`.

### consultations_calls 🔜 *(پس از MVP؛ تماس صوتی/تصویری خارج از D-18)*
`id`, `consultation_id FK`, `provider varchar(24)`, `room_ref varchar(128)`, `started_at`, `ended_at`, `duration_seconds integer`, `recording_consent_client boolean`, `recording_consent_expert boolean`, `recording_file_id NULL FK documents_files`, `end_reason varchar(24)`, `created_at`. ضبط فقط با رضایت هر دو طرف (و پس از بررسی حقوقی: OQ-LEGAL).

### consultations_status_history  (فقط-افزودنی)
ساختار مشابه booking_status_history.

---

## 9. ماژول messaging (پیام‌ها)

### messaging_conversations
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| kind | varchar(16) NN | `consultation`, `direct`, `support` |
| consultation_id | uuid NULL UQ FK | |
| last_seq | bigint NN default 0 | آخرین شمارهٔ پیام |
| last_message_at | timestamptz NULL | |
| is_locked | boolean NN default false | پس از پایان مشاوره/مسدودی |
| created_at | timestamptz NN | |

### messaging_participants
`conversation_id FK`, `user_id FK`, `joined_at`, `left_at NULL`, `last_read_seq bigint default 0`, `is_muted boolean`. PK `(conversation_id, user_id)`. ایندکس: `(user_id)`.

### messaging_messages
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| conversation_id | uuid NN FK | |
| seq | bigint NN | افزایشی در هر گفتگو |
| sender_id | uuid NULL FK | null برای پیام سیستمی |
| kind | varchar(12) NN | `text`, `image`, `file`, `voice`, `system` |
| body | text NULL | CHECK طول ≤ 4000 |
| attachment_file_id | uuid NULL FK documents_files | |
| reply_to_id | uuid NULL FK self | |
| client_msg_id | uuid NN | شناسهٔ تولیدشده در کلاینت برای Idempotency |
| created_at | timestamptz NN | |
| edited_at / deleted_at | timestamptz NULL | حذف نرم؛ نگهداری برای نظارت طبق سیاست |
UQ: `(conversation_id, seq)`, `(sender_id, client_msg_id)`. ایندکس: `(conversation_id, seq DESC)`.

### messaging_receipts *(اختیاری در MVP؛ P-08)*
`message_id FK`, `user_id FK`, `delivered_at`, `read_at`, PK `(message_id, user_id)`. (می‌توان در MVP فقط با `last_read_seq` اکتفا کرد؛ DECISIONS.)

---

## 10. ماژول payments (پرداخت)

### payments_orders
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN FK | پرداخت‌کننده |
| kind | varchar(20) NN | MVP: `consultation`, `booking`, `wallet_topup`. 🔜 آینده: `course`, `webinar`, `subscription`, `project_milestone` (CHECK در MVP فقط سه مقدار اول را می‌پذیرد) |
| reference_type / reference_id | varchar(32) / uuid NN | موجودیت مرتبط |
| amount_toman | bigint NN CHECK (>0) | |
| status | varchar(16) NN | `created`, `pending_payment`, `paid`, `cancelled`, `expired`, `refunded`, `partially_refunded` |
| idempotency_key | varchar(128) NN | |
| expires_at | timestamptz NULL | |
| metadata | jsonb NULL | |
| created_at / updated_at | timestamptz | |
UQ: `(user_id, idempotency_key)`. ایندکس: `(user_id, created_at DESC)`, `(reference_type, reference_id)`, `(status, expires_at)`.

### payments_payments
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| order_id | uuid NN FK | |
| method | varchar(10) NN | `gateway`, `wallet` |
| provider | varchar(32) NULL | کد PSP (OQ-PSP) |
| provider_authority | varchar(128) NULL | شناسهٔ تراکنش نزد PSP |
| provider_reference | varchar(128) NULL | شمارهٔ مرجع/پیگیری |
| card_pan_masked | varchar(19) NULL | فقط ماسک‌شده؛ هرگز شمارهٔ کامل |
| amount_toman | bigint NN CHECK (>0) | |
| status | varchar(12) NN | `initiated`, `pending`, `succeeded`, `failed`, `cancelled` |
| failure_code | varchar(48) NULL | |
| paid_at | timestamptz NULL | |
| ledger_entry_id | uuid NULL FK ledger_entries | |
| idempotency_key | varchar(128) NN | |
| raw_response | jsonb NULL | بدون داده‌ی حساس کارت |
| created_at / updated_at | timestamptz | |
UQ: `(provider, provider_authority) WHERE provider_authority IS NOT NULL`, `(order_id, idempotency_key)`. ایندکس: `(order_id)`, `(status, created_at)`.

### payments_refunds
`id`, `payment_id FK`, `order_id FK`, `amount_toman bigint NN CHECK (>0)`, `reason varchar(200)`, `status` (`requested`,`approved`,`processed`,`failed`,`rejected`), `requested_by`, `approved_by NULL`, `ledger_entry_id NULL FK`, `idempotency_key`, timestamps. UQ: `(payment_id, idempotency_key)`. قید سرویس: مجموع بازپرداخت‌ها ≤ مبلغ پرداخت.

### payments_commission_rules
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| scope | varchar(10) NN | `global`, `category`, `expert`, `service_kind` |
| category_id / expert_id | uuid NULL | |
| applies_to | varchar(20) NULL | نوع سفارش |
| percent_bp | integer NN CHECK (0..10000) | به basis point؛ 1500 = ۱۵٪ |
| fixed_toman | bigint NN default 0 | |
| valid_from | timestamptz NN | |
| valid_to | timestamptz NULL | |
| created_by | uuid NN | |
اولویت: expert > category > service_kind > global؛ قاعدهٔ اعمال‌شده در لحظهٔ تکمیل روی مشاوره/سفارش snapshot می‌شود.

### payments_invoices
`id`, `order_id UQ FK`, `number varchar(32) NN UQ` (دنباله‌ای قابل‌حسابرسی)، `buyer_user_id FK`, `buyer_organization_id NULL`, `subtotal_toman bigint`, `tax_toman bigint default 0`, `total_toman bigint`, `issued_at`, `file_id NULL`. (جزئیات مالیات پس از OQ-LEGAL-PAY.)

### payments_webhook_events
`id`, `provider varchar(32)`, `event_id varchar(128) NN`, `payload jsonb`, `signature_valid boolean`, `received_at`, `processed_at NULL`, `error text NULL`. UQ: `(provider, event_id)`.

---

## 11. ماژول ledger (دفترکل مالی؛ فقط-افزودنی)

### ledger_accounts
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| kind | varchar(20) NN | `user_wallet`, `escrow`, `platform_revenue`, `psp_clearing`, `payout_clearing`, `refund_clearing`, `tax_payable` |
| owner_user_id | uuid NULL FK | برای `user_wallet` |
| owner_organization_id | uuid NULL | |
| normal_side | varchar(6) NN | `debit` یا `credit` |
| is_active | boolean NN default true | |
| created_at | timestamptz NN | |
UQ: `(kind, owner_user_id) WHERE owner_user_id IS NOT NULL`؛ حساب‌های پلتفرمی یکتا به‌ازای `(kind)` (D-23: ستون ارز از مدل MVP حذف شده).

### ledger_entries  (سرِ سند)
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| entry_type | varchar(32) NN | `payment_capture`, `escrow_release`, `commission`, `refund`, `withdrawal`, `topup`, `adjustment`, `reversal` |
| reference_type / reference_id | varchar(32) / uuid NN | منبع سند |
| idempotency_key | varchar(160) NN UQ | هر اثر مالی دقیقاً یک بار |
| reverses_entry_id | uuid NULL UQ FK self | سند معکوس‌کننده |
| description | varchar(255) NULL | |
| posted_at | timestamptz NN | |
| created_by | uuid NULL | کاربر/سیستم |
ایندکس: `(reference_type, reference_id)`, `(posted_at)`.

### ledger_lines
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| entry_id | uuid NN FK ledger_entries | |
| account_id | uuid NN FK ledger_accounts | |
| direction | varchar(6) NN | `debit`, `credit` |
| amount_toman | bigint NN CHECK (amount_toman > 0) | |
| line_no | smallint NN | |
UQ: `(entry_id, line_no)`. ایندکس: `(account_id, entry_id)`.

**تغییرناپذیری و توازن**
- Trigger `BEFORE UPDATE OR DELETE` روی `ledger_entries` و `ledger_lines`: `RAISE EXCEPTION`؛ `REVOKE UPDATE, DELETE, TRUNCATE` از نقش برنامه.
- `CONSTRAINT TRIGGER ... DEFERRABLE INITIALLY DEFERRED`: برای هر `entry_id` مجموع `debit` = مجموع `credit` در انتهای تراکنش.
- اصلاح اشتباه فقط با ثبت سند معکوس (`reverses_entry_id`) و سند جدید.
- موجودی هر حساب = Σ(طرف عادی) − Σ(طرف مقابل) از `ledger_lines`.

### ledger_balance_snapshots  (مشتق، قابل بازسازی)
`account_id FK`, `as_of_entry_posted_at timestamptz`, `balance_toman bigint`, `entry_count integer`, `created_at`. فقط برای عملکرد؛ منبع حقیقت `ledger_lines` است. PK `(account_id, as_of_entry_posted_at)`.

نمونه حرکت (پرداخت ۱٬۰۰۰٬۰۰۰ تومان، کمیسیون ۱۵٪؛ همهٔ مبالغ تومان‌اند):
1. `payment_capture`: Dr `psp_clearing` 1,000,000 / Cr `escrow` 1,000,000
2. `escrow_release` + `commission` پس از تکمیل: Dr `escrow` 1,000,000 / Cr `user_wallet(expert)` 850,000 / Cr `platform_revenue` 150,000
3. `withdrawal`: Dr `user_wallet(expert)` X / Cr `payout_clearing` X

---

## 12. ماژول wallet (کیف پول و تسویه)

### wallet_wallets
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| user_id | uuid NN FK | |
| ledger_account_id | uuid NN UQ FK ledger_accounts | |
| cached_balance_toman | bigint NN default 0 | کش؛ همیشه با ledger قابل تطبیق (reconciliation دوره‌ای) |
| status | varchar(10) NN | `active`, `frozen`, `closed` |
| version | integer NN default 1 | |
| created_at / updated_at | timestamptz | |
UQ: `(user_id)`. CHECK: `cached_balance_toman >= 0`.

### wallet_bank_accounts
`id`, `user_id FK`, `holder_name varchar(120)`, `iban_enc bytea NN`, `iban_last4 varchar(4)`, `iban_hash char(64)` (برای یکتایی/جستجو)، `bank_name varchar(80)`, `verified_at NULL`, `is_default boolean`, `created_at`, `deleted_at`. UQ: `(user_id, iban_hash)`.

### wallet_withdrawal_requests
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| wallet_id | uuid NN FK | |
| bank_account_id | uuid NN FK | |
| amount_toman | bigint NN CHECK (>0) | |
| fee_toman | bigint NN default 0 | |
| status | varchar(12) NN | `requested`, `approved`, `processing`, `paid`, `failed`, `rejected` |
| reviewed_by | uuid NULL | |
| reviewed_at | timestamptz NULL | |
| reject_reason | text NULL | |
| hold_ledger_entry_id | uuid NULL FK | مبلغ در لحظهٔ درخواست از قابل‌برداشت کم می‌شود |
| idempotency_key | varchar(128) NN | |
| created_at / updated_at | timestamptz | |
UQ: `(wallet_id, idempotency_key)`. ایندکس: `(status, created_at)`.

### wallet_settlements
`id`, `withdrawal_request_id UQ FK`, `provider/bank_reference varchar(64)`, `status` (`processing`,`paid`,`failed`), `paid_at NULL`, `ledger_entry_id FK NULL`, `failure_reason`, `created_at`. ثبت نهایی دفترکل پس از تأیید پرداخت بانکی.

---

## 13. ماژول subscriptions (اشتراک‌ها) 🔜 پس از MVP

### subscriptions_plans
`id`, `code varchar(48) UQ`, `audience varchar(12)` (`expert`,`organization`,`client`), `name_fa`, `name_en NULL`, `price_toman bigint`, `currency`, `interval varchar(8)` (`month`,`year`), `features jsonb`, `is_active`, `created_at`.

### subscriptions_subscriptions
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| subject_type | varchar(8) NN | `user`, `org` |
| subject_id | uuid NN | |
| plan_id | uuid NN FK | |
| status | varchar(12) NN | `pending`, `active`, `past_due`, `cancelled`, `expired` |
| current_period_start / current_period_end | timestamptz NN | |
| cancel_at_period_end | boolean NN default false | |
| last_order_id | uuid NULL FK payments_orders | |
| created_at / updated_at | timestamptz | |
UQ جزئی: یک اشتراک فعال برای `(subject_type, subject_id, plan.audience)`. ایندکس: `(status, current_period_end)`.

---

## 14. ماژول social (شبکه اجتماعی) 🔜 پس از MVP (فاز 07)

### social_posts
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| author_id | uuid NN FK | |
| organization_id | uuid NULL FK | انتشار به نام سازمان |
| kind | varchar(8) NN | `text`, `image`, `video`, `article` |
| body | text NULL | CHECK طول ≤ 10000 |
| visibility | varchar(10) NN default 'public' | `public`, `followers` |
| status | varchar(10) NN | `published`, `hidden`, `removed`, `draft` |
| category_id | uuid NULL FK | |
| like_count / comment_count / bookmark_count | integer NN default 0 | کش |
| search_vector | tsvector NULL | |
| created_at / updated_at / deleted_at | timestamptz | |
ایندکس: `(author_id, created_at DESC)`, `(status, created_at DESC)`, `(category_id, created_at DESC)`, GIN `search_vector`.

### social_post_media
`id`, `post_id FK ON DELETE CASCADE`, `file_id FK`, `kind` (`image`,`video`), `sort_order smallint`, `width/height int NULL`, `duration_s int NULL`. UQ: `(post_id, sort_order)`.

### social_post_likes
`post_id FK`, `user_id FK`, `created_at`. PK `(post_id, user_id)`. ایندکس: `(user_id, created_at DESC)`.

### social_comments
`id`, `post_id FK`, `author_id FK`, `parent_id NULL FK self` (عمق ≤ 2 در service), `body text NN` (≤ 2000), `status` (`published`,`hidden`,`removed`), `like_count int`, timestamps, `deleted_at`. ایندکس: `(post_id, created_at)`, `(parent_id)`.

### social_follows
`follower_id FK`, `followee_id FK`, `created_at`. PK `(follower_id, followee_id)`، CHECK `follower_id <> followee_id`. ایندکس: `(followee_id)`.

### social_bookmarks
`user_id`, `post_id`, `created_at`, PK `(user_id, post_id)`.

### social_hashtags / social_post_hashtags
`social_hashtags(id, tag varchar(64) UQ normalized, usage_count)`؛ `social_post_hashtags(post_id, hashtag_id)` PK مرکب.

---

## 15. ماژول forums (انجمن و پرسش‌وپاسخ) 🔜 پس از MVP (فاز 07)

### forums_forums
`id`, `slug UQ`, `name`, `description`, `category_id NULL FK`, `rules text`, `is_active`, `created_by`, `created_at`.

### forums_moderators
`forum_id FK`, `user_id FK`, `granted_at`; PK `(forum_id, user_id)`.

### forums_threads
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| forum_id | uuid NN FK | |
| author_id | uuid NN FK | |
| kind | varchar(10) NN | `discussion`, `question` |
| title | varchar(200) NN | |
| body | text NN | |
| status | varchar(10) NN | `open`, `answered`, `closed`, `hidden`, `removed` |
| accepted_answer_id | uuid NULL FK forums_answers | |
| answer_count / view_count / vote_score | integer NN default 0 | کش |
| search_vector | tsvector NULL | |
| created_at / updated_at / deleted_at | timestamptz | |
ایندکس: `(forum_id, created_at DESC)`, `(kind, status)`, GIN `search_vector`.

### forums_answers
`id`, `thread_id FK`, `author_id FK`, `body text NN`, `is_expert_answer boolean` (بر اساس تأیید تخصص در حوزه، توسط service)، `status`, `vote_score int`, timestamps. ایندکس: `(thread_id, vote_score DESC)`.

### forums_votes
`id`, `target_type varchar(8)` (`thread`,`answer`), `target_id uuid`, `user_id FK`, `value smallint CHECK (value IN (-1, 1))`, `created_at`. UQ: `(target_type, target_id, user_id)`.

---

## 16. ماژول reviews (امتیاز و تجربه) 🔜 پس از MVP (فاز 07؛ OQ-06)

### reviews_reviews
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| consultation_id | uuid NN UQ FK | یک نظر به‌ازای هر مشاوره (AC-08) |
| client_id | uuid NN FK | باید همان `client_id` مشاوره باشد |
| expert_id | uuid NN FK | |
| rating | smallint NN CHECK (1..5) | |
| comment | text NULL | ≤ 2000 |
| status | varchar(10) NN | `published`, `pending`, `hidden`, `removed` |
| is_anonymous | boolean NN default false | |
| created_at / updated_at | timestamptz | |
ایندکس: `(expert_id, status, created_at DESC)`.

### reviews_replies
`id`, `review_id UQ FK`, `expert_id FK`, `body text`, `created_at`.

### reviews_expert_rating_aggregates  (مشتق)
`expert_id PK FK`, `rating_count`, `rating_sum`, `rating_avg numeric(3,2)`, `histogram jsonb` (۱ تا ۵), `updated_at`. با رویداد `review.published/removed` به‌روز می‌شود و در `experts_profiles` کش می‌شود.

---

## 17. ماژول learning (آموزش) 🔜 پس از MVP (فاز 08)

### learning_courses
`id`, `expert_id FK`, `organization_id NULL`, `slug UQ`, `title varchar(200)`, `summary text`, `description text`, `category_id NULL FK`, `price_toman bigint NN default 0`, `currency`, `status` (`draft`,`in_review`,`published`,`archived`), `cover_file_id NULL`, `level varchar(12) NULL`, `total_duration_s int default 0`, `enrollment_count int default 0`, `rating_avg numeric(3,2)`, `search_vector`, timestamps, `deleted_at`. ایندکس: `(status, category_id)`, GIN `search_vector`.

### learning_sections
`id`, `course_id FK CASCADE`, `title`, `sort_order int`, UQ `(course_id, sort_order)`.

### learning_lessons
`id`, `section_id FK CASCADE`, `kind` (`video`,`text`,`file`,`quiz`), `title`, `body text NULL`, `file_id NULL FK documents_files` (private، دسترسی با URL امضاشده فقط برای ثبت‌نام‌شدگان)، `duration_s int NULL`, `is_preview boolean default false`, `sort_order int`. UQ `(section_id, sort_order)`.

### learning_enrollments
`id`, `course_id FK`, `user_id FK`, `order_id FK payments_orders`, `status` (`active`,`refunded`,`revoked`), `progress_percent smallint CHECK (0..100)`, `enrolled_at`, `completed_at NULL`. UQ: `(course_id, user_id)`.

### learning_lesson_progress
`enrollment_id FK`, `lesson_id FK`, `completed_at`, `last_position_s int`; PK `(enrollment_id, lesson_id)`.

### learning_webinars
`id`, `host_expert_id FK`, `title`, `description`, `starts_at`, `ends_at` (CHECK `ends_at > starts_at`), `capacity int NULL`, `price_toman bigint default 0`, `currency`, `status` (`scheduled`,`live`,`ended`,`cancelled`), `stream_provider/stream_ref varchar`, `recording_file_id NULL`, timestamps. ایندکس: `(status, starts_at)`.

### learning_webinar_registrations
`id`, `webinar_id FK`, `user_id FK`, `order_id NULL FK`, `status` (`registered`,`attended`,`cancelled`,`refunded`), `registered_at`. UQ: `(webinar_id, user_id)`.

---

## 18. ماژول organizations (سازمان‌ها) 🔜 پس از MVP (فاز 09)

### organizations_organizations
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| slug | varchar(96) NN UQ | |
| name | varchar(160) NN | |
| legal_name | varchar(200) NULL | |
| registration_number_enc | bytea NULL | شمارهٔ ثبت/شناسهٔ ملی (رمزنگاری‌شده) |
| registration_number_last4 | varchar(4) NULL | |
| industry_category_id | uuid NULL FK catalog_categories | |
| description | text NULL | |
| logo_file_id | uuid NULL FK | |
| owner_user_id | uuid NN FK | |
| status | varchar(12) NN | `pending`, `verified`, `suspended` |
| created_at / updated_at / deleted_at | timestamptz | |

### organizations_members
`id`, `organization_id FK`, `user_id FK`, `role` (`org_admin`,`org_member`), `status` (`invited`,`active`,`removed`), `joined_at NULL`, timestamps. UQ: `(organization_id, user_id)`. (نقش دسترسی نهایی با `rbac_user_roles.organization_id` هم‌خوان نگه داشته می‌شود.)

### organizations_invitations
`id`, `organization_id FK`, `phone_e164 varchar(16)`, `role`, `token_hash char(64) UQ`, `invited_by FK`, `expires_at`, `accepted_at NULL`, `created_at`.

### organizations_services
`id`, `organization_id FK`, `title`, `description`, `category_id NULL`, `price_toman bigint NULL`, `currency`, `is_active`, timestamps.

---

## 19. ماژول projects (بازار پروژه‌های تخصصی) 🔜 پس از MVP (فاز 09؛ D-20)

> طراحی آینده. طبق D-20 این جدول‌ها و APIها در MVP ایجاد نمی‌شوند؛ ماژول در معماری حفظ شده است. مبالغ این بخش نیز تومان صحیح‌اند (D-19).

### projects_projects
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| client_id | uuid NN FK | کارفرما |
| organization_id | uuid NULL FK | |
| category_id | uuid NN FK | |
| title | varchar(200) NN | |
| description | text NN | |
| budget_min_toman / budget_max_toman | bigint NULL | CHECK `budget_max_toman >= budget_min_toman` |
| currency | char(3) ⏸ | **معلق OQ-09** (جدول آینده 🔜؛ D-23 شامل آن نیست) |
| deadline_at | timestamptz NULL | |
| bidding_ends_at | timestamptz NULL | |
| status | varchar(12) NN | `draft`, `open`, `awarded`, `in_progress`, `delivered`, `completed`, `cancelled`, `disputed` |
| awarded_bid_id | uuid NULL FK projects_bids | |
| bid_count | integer NN default 0 | |
| search_vector | tsvector NULL | |
| created_at / updated_at / deleted_at | timestamptz | |
ایندکس: `(status, category_id, created_at DESC)`, `(client_id)`, GIN `search_vector`.

### projects_attachments
`id`, `project_id FK`, `file_id FK`, `uploaded_by FK`, `created_at`. (فایل‌ها خصوصی؛ دسترسی برای کارفرما و متخصصانی که پیشنهاد داده‌اند.)

### projects_bids
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| project_id | uuid NN FK | |
| expert_id | uuid NN FK | |
| amount_toman | bigint NN CHECK (>0) | |
| currency | char(3) ⏸ | **معلق OQ-09** (جدول آینده 🔜؛ D-23 شامل آن نیست) |
| delivery_days | smallint NN CHECK (>0) | |
| proposal | text NN | |
| status | varchar(10) NN | `submitted`, `withdrawn`, `shortlisted`, `accepted`, `rejected` |
| created_at / updated_at | timestamptz | |
UQ: `(project_id, expert_id)`. ایندکس: `(project_id, status)`, `(expert_id, created_at DESC)`.

### projects_contracts
`id`, `project_id UQ FK`, `bid_id UQ FK`, `client_id`, `expert_id`, `total_toman bigint`, `currency`, `status` (`active`,`completed`,`cancelled`,`disputed`), `terms text`, `signed_by_client_at`, `signed_by_expert_at`, `created_at`.

### projects_milestones
`id`, `contract_id FK`, `title`, `description`, `amount_toman bigint NN CHECK (>0)`, `due_at NULL`, `status` (`pending`,`funded`,`submitted`,`accepted`,`rejected`,`released`,`disputed`), `order_id NULL FK payments_orders`, `submitted_at`, `accepted_at`, `sort_order`. قید سرویس: مجموع `amount` میلستون‌ها = `total_amount`. UQ `(contract_id, sort_order)`.

### projects_disputes
`id`, `contract_id FK`, `milestone_id NULL FK`, `opened_by FK`, `reason text`, `status` (`open`,`under_review`,`resolved`), `resolution` (`release_to_expert`,`refund_to_client`,`split`,`none`), `resolution_note`, `resolved_by NULL`, `opened_at`, `resolved_at NULL`. اجرای حکم از طریق ledger.

---

## 20. ماژول notifications (اعلان‌ها) — MVP: فقط Inbox درون‌برنامه‌ای (D-21)

> در MVP فقط **اعلان درون‌برنامه‌ای** وجود دارد؛ **Push و SMS پیاده‌سازی نمی‌شوند**. جدول `notifications_notifications` همان Inbox است. جدول‌های `notifications_preferences` و `notifications_deliveries` طراحی آینده‌اند (🔜) و در MVP ایجاد نمی‌شوند؛ اما معماری (پورت کانال‌ها؛ `ARCHITECTURE.md` §12) امکان افزودن Provider را حفظ می‌کند.

### notifications_notifications  (Inbox؛ MVP)
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | UUIDv4 |
| user_id | uuid NN FK identity_users | گیرنده |
| kind | varchar(48) NN | **نوع اعلان**، مثل `booking.confirmed`, `booking.cancelled`, `booking.expired`, `payment.succeeded`, `payment.failed`, `refund.processed`, `consultation.requested`, `consultation.accepted`, `consultation.completed`, `withdrawal.approved`, `withdrawal.rejected`, `credential.approved`, `credential.rejected`, `credential.needs_info` |
| level | varchar(8) NN default 'normal' | `normal`, `critical`؛ اعلان‌های حیاتی رزرو و پرداخت `critical` و در Inbox برجسته‌اند |
| title | varchar(160) NN | |
| body | text NN | |
| data | jsonb NULL | ارجاع (`reference_type`, `reference_id`) برای باز کردن صفحهٔ مرتبط؛ بدون داده‌ی حساس |
| dedup_key | varchar(160) NULL | برای تحمل رویدادهای تکراری (حداقل-یک‌بار)؛ مثلاً `payment.succeeded:<order_id>` |
| created_at | timestamptz NN | **زمان ایجاد** |
| read_at | timestamptz NULL | **وضعیت خوانده‌شدن**: NULL = خوانده‌نشده |
CHECK: `level IN ('normal','critical')`. UQ: `(user_id, dedup_key) WHERE dedup_key IS NOT NULL`. ایندکس: `(user_id, created_at DESC)`, `(user_id) WHERE read_at IS NULL`. حذف: نگهداشت طبق سیاست §25؛ اعلان‌ها مالی نیستند و جدول‌های مالی را تغییر نمی‌دهند.

### notifications_preferences 🔜 *(پس از MVP؛ همراه Push/SMS)*
`user_id FK`, `kind_group varchar(32)`, `channel` (`push`,`sms`,`email`؛ `inapp` همیشه فعال)، `enabled boolean`; PK `(user_id, kind_group, channel)`. اعلان‌های امنیتی/مالی حیاتی قابل غیرفعال‌سازی نیستند.

### notifications_deliveries 🔜 *(پس از MVP؛ برای Providerهای Push/SMS/Email)*
`id`, `notification_id FK`, `channel` (`push`,`sms`,`email`), `status` (`queued`,`sent`,`delivered`,`failed`), `provider varchar(32)`, `provider_ref varchar(128)`, `attempts smallint`, `last_error text`, `queued_at`, `sent_at NULL`. UQ: `(notification_id, channel)`. ایندکس: `(status, queued_at)`.

---

## 21. ماژول moderation (نظارت، تخلفات و پشتیبانی) 🔜 پس از MVP (OQ-07)

> طراحی آینده؛ شامل `moderation_*` و `support_*`. در MVP اختلاف مشاوره با وضعیت `disputed` در `consultations_*` و اقدام ادمین (FR-ADM-06) رسیدگی می‌شود.

### moderation_reports
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| reporter_id | uuid NN FK | |
| target_type | varchar(20) NN | `post`, `comment`, `thread`, `answer`, `message`, `review`, `expert`, `user`, `course`, `project` |
| target_id | uuid NN | |
| reason_code | varchar(32) NN | `spam`, `abuse`, `fraud`, `misinformation`, `impersonation`, `illegal`, `privacy`, `other` |
| details | text NULL | |
| case_id | uuid NULL FK moderation_cases | |
| created_at | timestamptz NN | |
UQ: `(reporter_id, target_type, target_id)` برای جلوگیری از گزارش تکراری باز. ایندکس: `(target_type, target_id)`, `(case_id)`.

### moderation_cases
`id`, `target_type`, `target_id`, `status` (`open`,`triaged`,`actioned`,`closed`,`appealed`), `priority smallint`, `assigned_to NULL FK`, `report_count int`, `opened_at`, `closed_at NULL`, `resolution varchar(24) NULL`. ایندکس: `(status, priority DESC, opened_at)`.

### moderation_actions  (فقط-افزودنی)
`id`, `case_id FK`, `actor_id FK`, `action` (`dismiss`,`warn`,`hide_content`,`remove_content`,`suspend_user`,`ban_user`,`restore`,`revoke_verification`), `reason text NN`, `duration_hours int NULL`, `created_at`. ایندکس: `(case_id, created_at)`.

### moderation_sanctions
`id`, `user_id FK`, `kind` (`warning`,`posting_restricted`,`suspended`,`banned`), `case_id FK`, `starts_at`, `ends_at NULL`, `revoked_at NULL`, `created_by`. ایندکس: `(user_id) WHERE revoked_at IS NULL`.

### moderation_appeals
`id`, `case_id FK`, `action_id FK`, `appellant_id FK`, `statement text`, `status` (`submitted`,`upheld`,`overturned`), `decided_by NULL`, `decision_note`, `created_at`, `decided_at NULL`. UQ: `(action_id, appellant_id)`.

### support_tickets
`id`, `user_id FK`, `category varchar(24)` (`account`,`payment`,`consultation`,`technical`,`report`,`other`), `subject varchar(200)`, `status` (`open`,`pending_user`,`pending_support`,`resolved`,`closed`), `priority smallint`, `assigned_to NULL FK`, `related_type/related_id NULL`, `created_at`, `updated_at`, `closed_at NULL`. ایندکس: `(user_id, created_at DESC)`, `(status, priority DESC)`.

### support_ticket_messages
`id`, `ticket_id FK`, `author_id FK`, `is_staff boolean`, `body text NN`, `attachment_file_id NULL FK`, `is_internal_note boolean default false`, `created_at`.

---

## 22. ماژول audit (حسابرسی و گزارش‌های امنیتی؛ فقط-افزودنی)

### audit_events
| فیلد | نوع | توضیح |
|---|---|---|
| id | uuid PK | |
| occurred_at | timestamptz NN | کلید پارتیشن (ماهانه) |
| actor_user_id | uuid NULL | |
| actor_roles | text[] NULL | نقش‌ها در لحظهٔ عمل |
| action | varchar(96) NN | مثلاً `documents.credential.view`, `finance.withdrawal.approve`, `rbac.role.grant` |
| target_type | varchar(48) NULL | |
| target_id | uuid NULL | |
| ip | inet NULL | |
| user_agent | varchar(255) NULL | |
| request_id | uuid NULL | |
| outcome | varchar(8) NN | `success`, `denied`, `error` |
| metadata | jsonb NULL | بدون رمز/توکن/داده‌ی حساس خام |
PK `(id, occurred_at)`. پارتیشن‌بندی RANGE روی `occurred_at`. ایندکس: `(actor_user_id, occurred_at DESC)`, `(target_type, target_id, occurred_at DESC)`, `(action, occurred_at DESC)`. تغییرناپذیر (trigger + REVOKE). برای ایمنی بیشتر، زنجیرهٔ هش اختیاری (`prev_hash`, `row_hash`) در Phase 12 بررسی شود.

### audit_security_events
`id`, `occurred_at`, `user_id NULL`, `kind varchar(40)` (`otp_failed`, `otp_locked`, `login_new_device`, `refresh_reuse_detected`, `rate_limited`, `privilege_change`, `suspicious_payment`, `webhook_signature_invalid`), `severity` (`info`,`warning`,`critical`), `ip inet NULL`, `device_id NULL`, `details jsonb`, `resolved_at NULL`, `resolved_by NULL`. ایندکس: `(severity, occurred_at DESC)`, `(user_id, occurred_at DESC)`.

### audit_blocklist
`id`, `kind` (`phone_hash`,`ip`,`device`), `value_hash char(64)` (یا `ip inet`), `reason`, `created_by`, `created_at`, `expires_at NULL`. UQ: `(kind, value_hash)`.

---

## 23. ماژول search (MVP) و ai (🔜 پس از MVP)

- **search**: جدول مجزا ندارد؛ از ستون‌های `search_vector` (GIN) و ایندکس‌های `pg_trgm` روی `experts_profiles`, `social_posts`, `forums_threads`, `learning_courses`, `projects_projects` استفاده می‌کند. نرمال‌سازی فارسی (یکسان‌سازی «ي/ی»، «ك/ک»، حذف اعراب و کشیده، نیم‌فاصله) در service پیش از ساخت `tsvector`. تنظیمات پیکربندی زبان FTS در Phase 04 تعیین می‌شود (پیکربندی `simple` + نرمال‌سازی؛ DECISIONS: P-07).
- **ai** (Phase 10، برنامه‌ریزی‌شده): `ai_embeddings(id, object_type, object_id, model varchar, dim smallint, embedding vector(N), content_hash char(64), created_at)` با UQ `(object_type, object_id, model)` و ایندکس HNSW/IVFFlat؛ نیازمند افزونهٔ `vector`. `ai_query_logs(id, user_id NULL, query_hash, model, created_at)` بدون ذخیرهٔ متن خام داده‌ی حساس. وابسته به تصمیم‌های OQ-AI.

---

## 24. نمای ارتباطات اصلی (ER خلاصه)

> روابط مربوط به ماژول‌های 🔜 (social، forums، reviews، learning، organizations، projects، moderation، subscriptions، ai) طراحی آینده‌اند و در MVP ایجاد نمی‌شوند. رابطهٔ `booking/consultations → payments_orders` در MVP تا فاز 06 بدون FK است.

```
identity_users 1─1 experts_profiles 1─* experts_services
identity_users 1─* rbac_user_roles *─1 rbac_roles *─* rbac_permissions
catalog_categories 1─* catalog_categories (درخت) ; *─* experts_profiles (experts_expert_categories)
experts_profiles 1─* documents_credentials *─1 documents_files
experts_profiles 1─* documents_verification_requests 1─* …_items *─1 documents_credentials
experts_profiles 1─* booking_availability_rules / _exceptions
booking_bookings *─1 experts_services ; 1─0..1 consultations_consultations
consultations_consultations 1─0..1 messaging_conversations 1─* messaging_messages
consultations_consultations 1─0..1 reviews_reviews 1─0..1 reviews_replies
payments_orders 1─* payments_payments 1─* payments_refunds
payments_* ─ ledger_entries 1─* ledger_lines *─1 ledger_accounts 1─0..1 wallet_wallets
wallet_wallets 1─* wallet_withdrawal_requests 1─0..1 wallet_settlements
subscriptions_subscriptions *─1 subscriptions_plans
social_posts 1─* social_comments / post_likes ; identity_users *─* identity_users (social_follows)
forums_forums 1─* forums_threads 1─* forums_answers
learning_courses 1─* learning_sections 1─* learning_lessons ; courses 1─* enrollments
organizations_organizations 1─* organizations_members
projects_projects 1─* projects_bids ; project 1─0..1 contracts 1─* milestones
moderation_reports *─1 moderation_cases 1─* moderation_actions ; cases 1─* appeals
audit_events / audit_security_events ← همهٔ ماژول‌ها (از طریق audit.services)
```

## 25. نگهداشت داده و حذف

| داده | سیاست پیشنهادی (قابل بازنگری پس از بررسی حقوقی: OQ-LEGAL-PRIVACY) |
|---|---|
| دفترکل و audit | نگهداری دائمی/طبق قانون؛ هرگز حذف |
| پیام‌های مشاوره | نگهداری طبق دورهٔ تعیین‌شده؛ حذف نرم کاربر فقط نمای او را مخفی می‌کند |
| مدارک | حذف رمزنگاری‌شده پس از رد/انصراف طبق مهلت؛ مدارک تأییدشده تا پایان حساب + مهلت |
| OTP | پاک‌سازی پس از ۳۰ روز |
| Idempotency keys | پاک‌سازی بر اساس `expires_at` |
| حساب غیرفعال | ناشناس‌سازی اطلاعات شخصی؛ حفظ ارجاع به رکوردهای مالی/حسابرسی با شناسهٔ ناشناس |

## 26. چک‌لیست پیاده‌سازی (Phase 01+)

0. در MVP فقط جدول‌های ماژول‌های MVP (§0.1) مهاجرت می‌شوند؛ هیچ جدول 🔜 ایجاد نمی‌شود. `payments_orders.kind` طبق §0.1 اعمال شود. ستون `currency` در جدول‌های MVP مهاجرت نمی‌شود (D-23)؛ هیچ CHECK/default ارزی وجود ندارد و `IRT` تأییدنشده است.

1. فعال‌سازی افزونه‌ها (`pg_trgm`, `btree_gist`) در اولین مهاجرت.
2. ایجاد مدل پایهٔ انتزاعی (UUIDv4 PK طبق D-22، `created_at`, `updated_at`).
3. مهاجرت‌های SQL خام برای: EXCLUDE constraint رزرو، triggerهای تغییرناپذیری و توازن دفترکل، پارتیشن audit.
4. نقش‌های DB: `app_rw` (بدون UPDATE/DELETE روی جدول‌های فقط-افزودنی)، `app_migrate`, `readonly_reporting`.
5. تست‌های دیتابیس برای هر محدودیت بالا (بخش `TESTING.md`).
6. تولید نمودار ER از مدل‌ها (ابزار خودکار) و افزودن به این سند.
