# گزارش Phase 02 — گام سوم: M2.4 (RBAC و seed نقش‌ها/مجوزها)

شاخه: `hamdanesh-phase-02-m2.4` (از `main` `9280ed3`) · PR #8 (Draft→آمادهٔ بازبینی؛ ادغام نشده) · مجوز: `docs/prompts/PHASE-02-EXECUTION-M2.4.md`. فقط Backend و فقط M2.4؛ M2.5–M2.8 و Phase 03 شروع نشده؛ PR #4 دست‌نخورده.

## 1. آنچه ساخته شد
- ماژول `apps/rbac` (لایه‌ها: `api → services → models`؛ FKها با رشتهٔ app-label، بدون import از identity): مدل‌ها `Role`، `Permission`، `RolePermission` (PK مرکب)، `UserRole`؛ migration `rbac.0001` (reversible).
- `services/catalog.py` (کاتالوگ صریح، بدون wildcard)، `services/seed.py` + `manage.py seed_rbac` (idempotent، اتمیک)، `services/access.py` (رابط عمومی)، `api/permissions.py` (`require_permission(code)` برای DRF).
- اتصال به identity: `user.roles` در پاسخ `otp/verify` = کدهای نقش‌های فعال واقعی (identity فقط از `rbac.services` استفاده می‌کند). رفتار OTP/JWT/refresh/نشست/deactivated تغییر نکرد.
- ۳ قرارداد import-linter جدید (جمعاً 8).
- **پس از دستور ناظر (P-23..P-25، 2026-12-14):** `client` پیش‌فرض هنگام login؛ `rbac.role.*` فقط برای `super_admin`؛ کنترل دونفرهٔ نقش‌های ممتاز با جدول `rbac_role_change_requests` (migrationهای `rbac.0002` و `0003`)؛ شاخه با `main` (`d2cb07f`) merge شد (بدون force).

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
| super_admin | ✔ | ✔ | ✔ | تصمیم مصوب P-24: تنها دارندهٔ مدیریت نقش؛ **بدون bypass/wildcard**؛ تغییر نقش ممتاز فقط با دو تأییدکنندهٔ متمایز |

مجوزهای مسیرهای موجود: همهٔ endpointهای فعلی (OTP، refresh، logout، نشست‌های خود کاربر) self-service یا عمومی‌اند و مجوز RBAC نمی‌خواهند؛ کنترل مالکیت (IDOR) همان قبلی است. مجوزهای ماژول‌های آینده (`documents.*`، `finance.*`، `consultations.*`) در همان فازها تعریف می‌شوند.

## 4. رفتار سرویس (fail-closed)
- `has_permission(user_id, code, organization_id=None)`: فقط اگر کاربر **نقش فعال** حاملِ آن مجوز داشته باشد؛ کاربر ناشناس/UUID نامعتبر، نقش لغوشده، مجوز ناشناس/بدشکل، scope/سازمان نامنطبق ⇒ رد. `organization_id=None` فقط انتساب‌های سراسری را می‌بیند.
- `assign_role`: مجوز `rbac.role.grant` در خود سرویس؛ نقش ناشناخته/آینده رد؛ scope نامنطبق رد؛ **خوداعطایی نقش ممتاز رد**؛ idempotent؛ رقابت همزمان با UQ جزئی (۸ thread ⇒ یک ردیف فعال). `revoke_role`: مجوز `rbac.role.revoke`؛ فقط `revoked_at`، تاریخچه می‌ماند؛ انتساب مجدد ردیف جدید می‌سازد.
- `assign_role_as_system`: انتساب سیستمی صریح (`granted_by` NULL، دلیل اجباری، لاگ)؛ فقط `client`/`expert`؛ از هیچ endpointی در دسترس نیست.
- `roles_of(actor, target)`: خود کاربر همیشه؛ دیگران فقط با `rbac.role.read` (IDOR).
- هیچ API عمومی/ادمین برای اعطای نقش ساخته نشد؛ `POST /admin/users/{id}/roles` به فاز ادمین موکول است. رویدادهای امنیتی تا M2.5 لاگ ساخت‌یافته‌اند (بدون شماره موبایل/توکن).

## 5. تصمیم‌های P-23..P-25 (مصوب ناظر با اختیار مالک؛ `docs/DECISIONS.md`) و باقی‌مانده
- **P-23:** `ensure_default_client_role` در همان تراکنش verify (اتمیک: شکست در اعطا کل login را rollback می‌کند و کد قابل‌استفاده می‌ماند)؛ idempotent و race-safe (۸ thread ⇒ یک ردیف)؛ هر login تخصیص ناقص را ترمیم می‌کند؛ اگر ردیف `client` در هر وضعیتی (فعال/لغوشده) وجود داشته باشد دوباره اعطا نمی‌شود؛ حساب محدود نقش نمی‌گیرد؛ اگر seed اجرا نشده باشد login نمی‌شکند ولی خطای `rbac_default_role_missing` لاگ می‌شود.
- **P-24:** `super_admin` تنها دارندهٔ `rbac.role.read|grant|revoke`. نقش ممتاز: `assign_role`/`revoke_role` ⇒ `ApprovalRequired`؛ مسیر `request_privileged_change` → `approve_privileged_change` با requester≠approver≠target (سرویس + CHECK دیتابیس)، تأییدکننده = کاربر احرازشدهٔ فراخوان (نه ورودی)، قفل ردیف، بررسی دوبارهٔ مجوز هر دو، انقضای ۲۴ ساعت (**انتخاب اجرایی من؛ مصوبهٔ مالک نیست**)، عدم replay. نقش غیرممتاز: یک دارندهٔ مجوز کافی است. endpoint/UI به M2.8 موکول؛ approver از «جریان تأیید مستقل» (جدول درخواست) گرفته می‌شود.
- **P-25:** bootstrap ساخته نشد (M2.8/M12). `organization_id` بدون FK می‌ماند.
- **باقی‌مانده/محدودیت‌ها:** بدون bootstrap هیچ کاربری `super_admin` ندارد (fail-closed). جلوگیری از lockout/حذف آخرین `super_admin` پیاده نشده (با ادمین/bootstrap). seed باید در استقرار با `manage.py seed_rbac` اجرا شود (عمداً data-migration نیست). مجوز فقط RBAC است؛ وضعیت حساب را لایهٔ احراز هویت اعمال می‌کند. لغو درخواست pending (cancel) ساخته نشد (انقضا کافی فرض شد).

## 6. تست‌ها
کل 270 ← **375** (105 تست جدید در M2.4). `test_rbac_seed_schema` (آزمون seed/constraint/CHECKهای request)، `test_rbac_access` (ماتریس مجوز، IDOR، انتساب/لغو، انتساب سیستمی، همزمانی، کنترل دونفره: دو super_admin، رد approver=requester/target، رد بدون مجوز، requester بی‌اختیار، انقضا، replay، لغو ممتاز، مسابقهٔ دو approver، رد self-elevation؛ P-23: یک‌بار، بدون اعطای مجدد پس از revoke، ترمیم، seed‌نشده، همزمانی)، `test_rbac_login_atomic` (rollback کل login)، `test_rbac_api` (roles واقعی در login، ترمیم، عدم بازگشت client لغوشده، حساب محدود، نادیده‌گرفتن ورودی نقش، DRF permission، service رد می‌کند حتی با view فقط `IsAuthenticated`، ممتاز بدون تأیید ⇒ 403).
**محلی** (PostgreSQL 16.15، Redis 7.0.15 — نه نسخه‌های CI): 375 passed (پس از اصلاح blocker؛ پیش‌تر 370)؛ ruff، format، mypy (104 فایل)، import-linter (8/0)، `makemigrations --check`، `spectacular --fail-on-warn` rc=0؛ migration از صفر + `rbac zero` + apply + `identity 0001` + apply + seed دوبار OK. وابستگی جدید ندارد.
**Mutation محلی (هر ۱۸ مورد fail ایجاد کرد):** ۸ مورد قبلی (لغوشده معتبر، نادیده‌گرفتن scope، حذف رد خوداعطایی، حذف بررسی مجوز assign/revoke، انتساب سیستمی ممتاز، حذف IDOR، نقش لغوشده در active) و ۱۰ مورد جدید: اعطای مجدد client پس از revoke، approver=requester، approver=target، اعطای مستقیم ممتاز، لغو مستقیم ممتاز، نادیده‌گرفتن انقضا، عدم بررسی مجوز approver، عدم بررسی مجدد مجوز requester، self-request، حذف قفل ردیف، حذف hook نقش پیش‌فرض در login.

## 6.1 اصلاح پس از بازبینی مستقل (blocker، 2026-12-14)
**یافته (معتبر):** `uq_rbac_change_pending` روی هر ردیف `pending` اعمال می‌شد و انقضا فقط هنگام approve بررسی می‌شد؛ پس درخواست منقضی‌شده نه قابل‌اجرا بود و نه اجازهٔ درخواست تازه می‌داد (و catch گسترده همان ردیف مرده را برمی‌گرداند). **اصلاح:** وضعیت تاریخی `expired` (migration `rbac.0003`، CHECK به‌روز)؛ `request_privileged_change` در همان تراکنش، pendingهای منقضی‌شدهٔ همان کلید را به `expired` می‌برد و سپس درخواست جدید می‌سازد؛ catch فقط برای `uq_rbac_change_pending` معنای idempotency دارد و سایر IntegrityErrorها بالا می‌روند. docstring `assign_role_as_system` با P-23 هماهنگ شد. **تست جدید (5):** درخواست دوم پس از TTL ⇒ شناسهٔ جدید و `created=True`، درخواست اول `expired` و غیرقابل‌approve، تاریخچه حفظ؛ pending زنده بسته نمی‌شود و idempotent می‌ماند؛ IntegrityError غیرمرتبط بلعیده نمی‌شود؛ مسابقهٔ دو درخواست همزمان پس از انقضا ⇒ دقیقاً یک pending جدید؛ CHECK/UQ برای `expired`. کل تست: **375**. Mutation (حذف بستن منقضی‌ها: 2 fail؛ بلع هر IntegrityError: 1 fail). migration: apply/rollback به `0002`/apply/`rbac zero`/apply OK. **CI این اصلاح در بخش 7 ثبت می‌شود.**

## 6.2 بازبینی تکمیلی: ادعای ناسازگاری مدل/migration (2026-12-14)
ادعا: `_CHANGE_STATUSES` هنوز بدون `expired` است. **راستی‌آزمایی:** در `adcaecf` (HEAD هنگام بازبینی اول) ثابت قدیمی بود، ولی در `30339be` و `f27e3d7` و HEAD فعلی `("pending", "executed", "expired")` است؛ `Status.ALL` و قید `ck_rbac_change_status` مدل همین سه مقدار را دارند، `makemigrations --check` ⇒ «No changes detected» (rc=0)، قید واقعی در PostgreSQL هر سه مقدار را می‌پذیرد، و migration apply → rollback به `0002` → apply → `rbac zero` → apply OK است. بنابراین drift در HEAD وجود ندارد؛ برای جلوگیری از بازگشت آن، تست محافظ `test_model_state_matches_migrations_and_includes_the_expired_status` اضافه شد (با بازگرداندن ثابت قدیمی fail می‌شود). کل تست: **376**. مدل/migration تغییر نکرد و migration جدیدی تولید نشد.

## 7. CI
- اجرای قبلی (پیش از دستور ناظر و P-23..P-25): Run 49196879018 / 49196872160 روی `d333278` — ۵/۵ job، 344 passed. **شواهد نهایی نیست.** `compose-smoke` در دو Run مستنداتی `35891a0` به‌علت `curl | head` با pipefail شکست خورد (اشکال زیرساختی، اصلاح‌شده جداگانه در PR #9 → `main` `d2cb07f`).
- اجرای قبلی (پس از P-23..P-25، پیش از اصلاح blocker؛ شواهد نهایی نیست): Run **49229712164** (pull_request) و 49229706156 (push) روی `72cf343e227b0ebbd47acdd9344cc1e8814ffd47`؛ هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`؛ job تست: **370 passed, 1 warning** روی PostgreSQL 17.12؛ `compose-smoke` روی هر دو event سبز (با اصلاح PR #9 در `main`). commitهای بعدی فقط مستنداتی‌اند و بازاعتبارسنجی کد نیستند. PR #8 باز/Draft و ادغام‌نشده؛ Phase 02 COMPLETE نیست.
- **آخرین اعتبارسنجی CI کد (پس از اصلاح blocker بازبینی مستقل):** Run **49231416457** (pull_request) و 49231410726 (push) روی `30339beff96cc09a05a288dc918bfc4fada5ec8b`؛ هر پنج job (`lint`، `test`، `docker`، `security`، `compose-smoke`) `success`؛ job تست: **375 passed, 1 warning** روی PostgreSQL 17.12. commitهای بعدی فقط مستنداتی‌اند و بازاعتبارسنجی کد نیستند. PR #8 باز؛ ادغام‌نشده؛ Phase 02 COMPLETE نیست.

## 8. فایل‌ها
جدید: `backend/apps/rbac/**` (شامل migration `0002`)، `tests/{rbac_helpers.py, api/rbac_urls.py, api/test_rbac_api.py, integration/test_rbac_seed_schema.py, integration/test_rbac_access.py, integration/test_rbac_login_atomic.py}`، این گزارش. تغییر: `config/settings/base.py` (+`apps.rbac`)، `pyproject.toml` (3 قرارداد)، `identity/api/{views,serializers}.py` (roles)، `identity/services/otp.py` (hook نقش پیش‌فرض)، `docs/{DATABASE,API,SECURITY,DECISIONS}.md`، `CHANGELOG.md`، `NEXT.md`.
