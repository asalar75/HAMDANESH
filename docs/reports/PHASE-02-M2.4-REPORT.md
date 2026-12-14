# گزارش Phase 02 — گام سوم: M2.4 (RBAC و seed نقش‌ها/مجوزها)

شاخه: `hamdanesh-phase-02-m2.4` (از `main` `9280ed3`) · PR #8 (Draft→آمادهٔ بازبینی؛ ادغام نشده) · مجوز: `docs/prompts/PHASE-02-EXECUTION-M2.4.md`. فقط Backend و فقط M2.4؛ M2.5–M2.8 و Phase 03 شروع نشده؛ PR #4 دست‌نخورده.

## 1. آنچه ساخته شد
- ماژول `apps/rbac` (لایه‌ها: `api → services → models`؛ FKها با رشتهٔ app-label، بدون import از identity): مدل‌ها `Role`، `Permission`، `RolePermission` (PK مرکب)، `UserRole`؛ migration `rbac.0001` (reversible).
- `services/catalog.py` (کاتالوگ صریح، بدون wildcard)، `services/seed.py` + `manage.py seed_rbac` (idempotent، اتمیک)، `services/access.py` (رابط عمومی)، `api/permissions.py` (`require_permission(code)` برای DRF).
- اتصال به identity: `user.roles` در پاسخ `otp/verify` = کدهای نقش‌های فعال واقعی (identity فقط از `rbac.services` استفاده می‌کند). رفتار OTP/JWT/refresh/نشست/deactivated تغییر نکرد.
- ۳ قرارداد import-linter جدید (جمعاً 8).

## 2. migration و constraintها
`rbac.0001` (وابسته به `identity.0002`): `rbac_roles` (CHECK scope)، `rbac_permissions`، `rbac_role_permissions` (PK `(role_id, permission_id)`)، `rbac_user_roles` (UQ جزئی `uq_rbac_user_role_active` روی `(user_id, role_id, COALESCE(organization_id, nil-uuid)) WHERE revoked_at IS NULL`؛ CHECK `revoked_at >= granted_at`؛ ایندکس `(user_id)`؛ FKها `PROTECT`). تأییدشده روی PostgreSQL: از صفر، `migrate rbac zero`، apply مجدد، و `migrate identity 0001` (rollback زنجیره‌ای) + apply.
**انحراف از قرارداد:** `organization_id` بدون FK (جدول `organizations_organizations` وجود ندارد و ساختش ممنوع بود) ⇒ P-25.

## 3. نقش/مجوزهای seedشده
نقش‌ها (همه `platform`، `is_system`): `client`، `expert`، `verifier`، `finance_admin`، `super_admin`. **seed نشده‌اند (تعریف آینده):** `org_admin`، `moderator`، `support_agent`. مجوزها: `rbac.role.read` (مشاهدهٔ نقش‌های دیگران)، `rbac.role.grant`، `rbac.role.revoke`. هیچ کاربر/شماره/حساب/انتسابی ساخته نمی‌شود.

### ماتریس نقش↔مجوز (و دلیل)
| نقش | `rbac.role.read` | `rbac.role.grant` | `rbac.role.revoke` | دلیل |
|---|---|---|---|---|
| client | — | — | — | هیچ endpoint نقش‌محور برای client نیست |
| expert | — | — | — | همان |
| verifier | — | — | — | مجوزهای `documents.*` متعلق به Phase 03 است؛ در M2.4 تعریف نشد |
| finance_admin | — | — | — | مجوزهای `finance.*` متعلق به فاز مالی است |
| super_admin | — | — | — | **بدون bypass/wildcard؛** دارندهٔ مدیریت نقش مشخص نیست ⇒ **سؤال باز P-24** |

مجوزهای مسیرهای موجود: همهٔ endpointهای فعلی (OTP، refresh، logout، نشست‌های خود کاربر) self-service یا عمومی‌اند و مجوز RBAC نمی‌خواهند؛ کنترل مالکیت (IDOR) همان قبلی است. مجوزهای ماژول‌های آینده (`documents.*`، `finance.*`، `consultations.*`) در همان فازها تعریف می‌شوند.

## 4. رفتار سرویس (fail-closed)
- `has_permission(user_id, code, organization_id=None)`: فقط اگر کاربر **نقش فعال** حاملِ آن مجوز داشته باشد؛ کاربر ناشناس/UUID نامعتبر، نقش لغوشده، مجوز ناشناس/بدشکل، scope/سازمان نامنطبق ⇒ رد. `organization_id=None` فقط انتساب‌های سراسری را می‌بیند.
- `assign_role`: مجوز `rbac.role.grant` در خود سرویس؛ نقش ناشناخته/آینده رد؛ scope نامنطبق رد؛ **خوداعطایی نقش ممتاز رد**؛ idempotent؛ رقابت همزمان با UQ جزئی (۸ thread ⇒ یک ردیف فعال). `revoke_role`: مجوز `rbac.role.revoke`؛ فقط `revoked_at`، تاریخچه می‌ماند؛ انتساب مجدد ردیف جدید می‌سازد.
- `assign_role_as_system`: انتساب سیستمی صریح (`granted_by` NULL، دلیل اجباری، لاگ)؛ فقط `client`/`expert`؛ از هیچ endpointی در دسترس نیست.
- `roles_of(actor, target)`: خود کاربر همیشه؛ دیگران فقط با `rbac.role.read` (IDOR).
- هیچ API عمومی/ادمین برای اعطای نقش ساخته نشد؛ `POST /admin/users/{id}/roles` به فاز ادمین موکول است. رویدادهای امنیتی تا M2.5 لاگ ساخت‌یافته‌اند (بدون شماره موبایل/توکن).

## 5. تصمیم‌های باز (برای مالک؛ بقیهٔ RBAC متوقف نشد)
- **P-23 — نقش پیش‌فرض `client`:** قرارداد روشن نیست (مثال API.md فقط نمونه است). **انجام‌شده:** انتساب خودکار نیست (`roles: []` برای کاربر جدید). **پیامد:** تا تصمیم، هیچ کاربری نقش client ندارد؛ با تأیید، یک فراخوانی `assign_role_as_system` در مسیر ثبت‌نام کافی است.
- **P-24 — دارندهٔ `rbac.role.*` و «تأیید دوم»:** هیچ grant پیش‌فرض داده نشد؛ بدون آن، اعطای نقش فقط از طریق تست/ابزار آینده ممکن است. تأیید دوم پیاده نشده.
- **P-25 — bootstrap اولین مدیر و FK سازمان.** بدون bootstrap، هیچ کاربری نقش ممتاز ندارد (ایمن‌ترین حالت).
- seed باید در استقرار با `manage.py seed_rbac` اجرا شود (عمداً data-migration نیست تا migrationها فقط schema بمانند).
- محدودیت‌های شناخته‌شده: مجوز فقط بر پایهٔ RBAC است؛ وضعیت حساب (suspended/banned/deactivated) را لایهٔ احراز هویت اعمال می‌کند (قبل از رسیدن به RBAC). جلوگیری از lockout آخرین super_admin هنوز نیست (bootstrap/ادمین پس از تصمیم).

## 6. تست‌ها
تست جدید: ۷۴ (کل 270 ← 344). `test_rbac_seed_schema` (۲۰): seed (نقش‌های درست، سه نقش آینده نه، بدون کاربر/انتساب، idempotent، اتمیک با شکست وسط seed، عدم بازنویسی/drift)، یکتایی‌ها، PK مرکب، UQ جزئی (از جمله NULL سازمان)، انتساب مجدد پس از revoke، CHECKها. `test_rbac_access` (۳۹): ماتریس مجاز/غیرمجاز/ناشناس/نقش ناشناخته/scope mismatch، نقش لغوشده، هیچ مجوزی برای نقش‌های ممتاز seedشده، self-grant ممتاز، انتساب بدون مجوز، idempotency، نقش آینده/ناشناخته، کاربر ناشناخته، revoke با حفظ تاریخچه، IDOR در `roles_of`، انتساب سیستمی، لاگ بدون شماره، همزمانی. `test_rbac_api` (۱۵): `roles` واقعی در login، لغو ⇒ ورود بعدی بدون نقش، بدون نقش خودکار، نادیده‌گرفتن فیلدهای role/roles/is_staff از ورودی، OpenAPI بدون مسیر نقش، DRF permission، لغو فوری، anonymous، service رد می‌کند حتی با view فقط `IsAuthenticated` (IDOR).
**محلی** (PostgreSQL 16.15، Redis 7.0.15 — نه نسخه‌های CI): 344 passed؛ ruff، format، mypy (103 فایل)، import-linter (8/0)، `makemigrations --check`، `spectacular --fail-on-warn` rc=0. وابستگی جدیدی اضافه نشد (pip-audit بدون تغییر).
**Mutation محلی (همه fail ایجاد کردند):** لغوشده هنوز معتبر (1)، نادیده‌گرفتن scope (1)، حذف رد خوداعطایی (1)، حذف بررسی مجوز assign (1)، انتساب سیستمی نقش ممتاز (1)، حذف IDOR در `roles_of` (1)، نقش لغوشده در `active_role_codes` (1)، حذف بررسی مجوز revoke (1).

## 7. CI
Run **49196879018** (pull_request) و 49196872160 (push) روی `d333278432b4a574facc0e2a0cf50b882c07a35e` (کد/تست M2.4): هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`؛ job تست: `collected 344 items`، **344 passed, 1 warning** روی PostgreSQL 17.12. کامیت‌های بعدی این شاخه (در صورت وجود) فقط مستنداتی‌اند و بازاعتبارسنجی کد نیستند. PR #8 باز و ادغام‌نشده؛ Phase 02 COMPLETE نیست.

## 8. فایل‌ها
جدید: `backend/apps/rbac/**`، `tests/{rbac_helpers.py, api/rbac_urls.py, api/test_rbac_api.py, integration/test_rbac_seed_schema.py, integration/test_rbac_access.py}`، این گزارش. تغییر: `config/settings/base.py` (+`apps.rbac`)، `pyproject.toml` (3 قرارداد)، `identity/api/{views,serializers}.py` (roles)، `docs/{DATABASE,API,SECURITY,DECISIONS}.md`، `CHANGELOG.md`، `NEXT.md`.
