# DEPLOYMENT — معماری استقرار (HamDanesh)

نسخه: 0.2 (به‌روز طبق D-21 و P-04، P-12، P-13) · **این سند فقط طراحی است.** در Phase 00 هیچ سرور، دیتابیس، دامنه، سرویس ابری یا سرویس پولی ایجاد/فعال نشده است. انتخاب محل میزبانی و ارائه‌دهنده‌ها وابسته به تصمیم‌های OQ-HOST، OQ-LEGAL-PRIVACY و OQ-SMS/PSP/PUSH است.

## 1. اصول

1. Docker برای همهٔ محیط‌ها؛ ایمیج یکسان از dev تا prod، تفاوت فقط در پیکربندی.
2. پیکربندی از متغیر محیطی/Secret Manager (اصل ۱۲-factor)؛ **هیچ راز در مخزن**.
3. استقرار تکرارپذیر و بازگشت‌پذیر (rollback)؛ مهاجرت دیتابیس سازگار با نسخهٔ قبل (expand/contract).
4. MVP کم‌هزینه: کمترین قطعات متحرک؛ مقیاس‌پذیری افقی لایه‌های stateless.
5. مستقل از ارائه‌دهنده (provider-agnostic): فقط S3-compatible، PostgreSQL استاندارد، Redis استاندارد، Docker.

## 2. محیط‌ها

| محیط | هدف | داده | دسترسی |
|---|---|---|---|
| `local` | توسعه با Docker Compose | ساختگی | توسعه‌دهنده |
| `ci` | تست خودکار | زودگذر | CI |
| `staging` | آزمایشی (پیش‌انتشار)، نزدیک به prod | ساختگی/ناشناس‌شده؛ **هرگز داده‌ی واقعی** | تیم محدود |
| `production` | عملیاتی | واقعی | حداقلی، با audit |

## 3. اجزای استقرار

```
Internet ─ DNS ─ CDN/WAF (اختیاری) ─ Reverse Proxy (Nginx/Traefik، TLS)
   ├── api      (Django ASGI: Uvicorn/Daphne + Gunicorn workers)  ← stateless، N نمونه
   ├── worker   (Celery، همان ایمیج)                              ← stateless
   ├── beat     (زمان‌بند، تک‌نمونه)
   ├── admin-web (Next.js، build ثابت یا Node)
   ├── postgres (Primary + Backup/PITR؛ بعداً Replica خواندنی)
   ├── redis    (cache، channel layer، broker)
   └── object storage (S3-compatible: bucket private + public)
```
- WebSocket از همان `api` ASGI سرو می‌شود (sticky لازم نیست چون Redis channel layer).
- فایل‌های استاتیک ادمین/رسانهٔ عمومی از CDN/آبجکت‌استورج.
- سرویس‌های خارجی (تحویل OTP، PSP، و پس از MVP: WebRTC، AI، Push/SMS اعلان) از طریق Adapter؛ در staging با Fake یا sandbox. در MVP هیچ Provider اعلان (Push/SMS) مستقر نمی‌شود (D-21).
- Celery (worker + beat) با Redis (P-04) در Compose/استقرار وجود دارد؛ همهٔ عملیات MVP الزاماً ناهمگام نیستند.

### الگوی MVP (کم‌هزینه)
یک (یا دو) ماشین مجازی: Compose/Swarm یا یک خوشهٔ کوچک؛ Postgres و Redis مدیریت‌شده یا کانتینر با ولوم پایدار و پشتیبان بیرونی. افزایش تدریجی: جداسازی DB روی ماشین مجزا → Replica → چند نمونه API → Managed services. تصمیم نهایی پس از OQ-04 و OQ-HOST.

## 4. ساختار فایل‌های استقرار (برای Phase 01 — هنوز ایجاد نشده)

```
deploy/
  docker/ (Dockerfile.backend, Dockerfile.admin)
  compose/ (compose.dev.yml, compose.staging.yml, compose.prod.yml)
  nginx/ (conf مثال)
  scripts/ (backup.sh، restore.sh، migrate.sh)  ← بدون راز
.env.example  ← فقط نام کلیدها و مقادیر ساختگی
```

### 4.1 اجرای محلی (Phase 01)
`deploy/docker/Dockerfile.backend` (چندمرحله‌ای، کاربر غیرroot، HEALTHCHECK) و `deploy/compose/compose.dev.yml` (db، redis، migrate، backend، worker، beat؛ پورت‌ها فقط روی `127.0.0.1`). تنظیمات: `config.settings.{dev,test,prod}`؛ `manage.py` پیش‌فرض dev، ولی `asgi/wsgi` و ایمیج پیش‌فرض **prod**‌اند. prod بدون `DJANGO_SECRET_KEY` و `DJANGO_ALLOWED_HOSTS` بالا نمی‌آید. CORS فعلاً فعال نیست (هیچ کلاینت cross-origin وجود ندارد)؛ فعال‌سازی صریح در مرحلهٔ ادمین‌وب. نکات امنیتی: `DJANGO_ALLOWED_HOSTS` در prod باید شامل میزبانی باشد که HEALTHCHECK ایمیج با هدر `Host` می‌فرستد (اولین مقدار فهرست)؛ `SECURE_PROXY_SSL_HEADER` فقط پشت reverse proxy مورد اعتماد معتبر است (سرویس نباید مستقیم در اینترنت باشد)؛ `CsrfViewMiddleware` عمداً نصب نیست چون نه session داریم نه cookie-auth — با تصمیم احراز هویت در Phase 02 بازبینی شود. **هیچ‌یک از این‌ها هنوز اجرا نشده است** (`docs/qa/PHASE-01-ENV-CHECKLIST.md`).

## 5. پیکربندی و رازها

- متغیرها (نمونهٔ نام‌ها): `DJANGO_SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `S3_ENDPOINT` (فاز storage آینده؛ در Phase 01 استفاده/provision نمی‌شود), `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET_PRIVATE`, `S3_BUCKET_PUBLIC`, `JWT_SIGNING_KEY`, `FIELD_ENCRYPTION_KEY`, `OTP_PROVIDER_*` (OQ-SMS), `PSP_*`, `SENTRY_DSN` (اختیاری).
- محیط prod: Secret Manager/ابزار مشابه؛ دسترسی حداقلی؛ چرخش دوره‌ای؛ کلید رمزنگاری فیلد جدا از کلید JWT و خارج از دیتابیس.
- CI: Secrets مخزن GitHub فقط برای مراحل لازم؛ بدون چاپ در لاگ.
- `DEBUG=False` در staging/prod؛ `ALLOWED_HOSTS` و CORS صریح.

## 6. فرایند استقرار

1. PR → CI (lint، تست، امنیت، build) → ادغام در `main` (پس از تأیید).
2. Tag نسخه (`vX.Y.Z`) → ساخت ایمیج با تگ نسخه و commit SHA.
3. استقرار در staging خودکار؛ smoke test؛ تأیید دستی.
4. استقرار prod با تأیید دستی؛ **مهاجرت‌ها قبل از سوییچ ترافیک**؛ rolling/blue-green.
5. Rollback: بازگشت به ایمیج قبلی؛ مهاجرت‌ها طوری نوشته می‌شوند که نسخهٔ قبلی با اسکیمای جدید کار کند (حذف ستون فقط دو انتشار بعد).
6. پس از استقرار: بررسی health/metrics/لاگ خطا؛ ثبت در CHANGELOG.

## 7. دیتابیس: پشتیبان‌گیری و بازیابی

- پشتیبان منطقی/فیزیکی روزانه + آرشیو WAL برای PITR؛ رمزنگاری‌شده؛ نگهداری در مکان جدا از سرور اصلی.
- RPO هدف: ≤ ۱۵ دقیقه؛ RTO هدف: ≤ ۴ ساعت (هدف‌های پیشنهادی؛ پس از OQ-04 بازنگری).
- **تست بازیابی ماهانه** با ثبت نتیجه.
- مهاجرت‌های پرریسک (جدول بزرگ/ایندکس) با `CONCURRENTLY` و پنجرهٔ مشخص.
- نقش‌های DB: `app_rw`, `app_migrate`, `readonly_reporting` (DATABASE.md §26)؛ اتصال TLS.

## 8. شبکه و امنیت زیرساخت

- فقط پورت‌های 80/443 عمومی؛ Postgres/Redis فقط در شبکهٔ خصوصی؛ فایروال؛ SSH با کلید و محدود.
- TLS خودکار (Let's Encrypt یا معادل داخلی)، HSTS؛ WAF/DDoS در صورت دسترسی.
- ایمیج‌ها: غیرroot، حداقلی، اسکن؛ به‌روزرسانی دوره‌ای پایه.
- ایزوله‌سازی کارگرهای پردازش فایل (اسکن بدافزار) از API.
- دسترسی ادمین به prod: VPN/bastion + 2FA + audit.

## 9. مشاهده‌پذیری

- لاگ: JSON به stdout → جمع‌آوری مرکزی (Loki/ELK/معادل)؛ بدون داده‌ی حساس.
- متریک: Prometheus-compatible (درخواست، تأخیر، خطا، طول صف، اتصال DB، تأخیر WebSocket).
- هشدار: خطای 5xx، تأخیر، صف انباشته، شکست پشتیبان، اختلاف reconciliation، رشد OTP ناموفق.
- ردیابی خطا: Sentry-compatible (خودمیزبان یا غیرفعال تا تأیید؛ جلوگیری از ارسال داده‌ی حساس).
- Health: `/api/v1/health/live` و `/ready` برای orchestrator.

## 10. مقیاس‌پذیری

| لایه | راهبرد |
|---|---|
| API/Worker | افزودن نمونه؛ stateless |
| WebSocket | افزایش نمونه + Redis channel layer؛ در صورت نیاز سرویس realtime مجزا |
| DB | بهینه‌سازی ایندکس → Replica خواندنی → پارتیشن (audit، پیام‌ها) |
| جستجو | PostgreSQL FTS → موتور جستجوی مجزا (P-07) |
| فایل/ویدئو | CDN و ذخیره‌ساز S3؛ ترنسکد جدا (در آینده) |

## 11. موبایل و ادمین

- **Flutter**: ساخت Android (AAB/APK) و iOS از طریق CI؛ امضای برنامه با کلیدهای خارج از مخزن؛ کانال‌های distribution آزمایشی (Firebase App Distribution یا معادل داخلی؛ OQ-STORE)؛ پرچم ویژگی و حداقل نسخهٔ اجباری از `/meta/app-config`.
- **Admin**: Next.js پشت همان reverse proxy؛ دامنهٔ جدا (`admin.<domain>`)؛ دسترسی شبکه‌ای محدود (allowlist/VPN) در prod.

## 12. نیازمندی‌های پیش از اولین استقرار واقعی

1. تصمیم OQ-HOST (محل/نوع میزبانی) و بررسی حقوقی داده.
2. تصمیم مالک دربارهٔ کانال تحویل OTP (OQ-SMS) و انتخاب PSP و تست sandbox.
3. دامنه و گواهی TLS.
4. پشتیبان و تست بازیابی موفق.
5. تست نفوذ و رفع یافته‌ها (Phase 12).
6. Runbook رخداد و تماس‌های اضطراری.

## 13. آنچه عمداً در Phase 00 انجام نشده

ایجاد سرور/دیتابیس/باکت، ثبت دامنه، اتصال سرویس پولی/خارجی، قرار دادن راز یا فایل `.env` واقعی.

## Phase 01 — Smoke test واقعی Compose (2026-12-12)
`bash deploy/scripts/compose-smoke.sh` (نیازمند Docker Engine + Compose v2 و دسترسی به registry): build، `up --wait`، migrate exit 0، health سرویس‌ها، endpointهای live/ready/schema، قطع و بازیابی واقعی Redis و DB، بررسی لاگ (traceback/راز)، `down` بدون حذف volume. در CI به‌صورت job `compose-smoke` اجرا می‌شود. MinIO از Compose حذف شده است (P-19)؛ در Phase 01 هیچ سرویس object storage محلی provision نمی‌شود و قرارداد S3-compatible به فاز storage آینده موکول است. Redis: `redis:8.2.13-alpine` (P-20). Celery beat فایل schedule را در `/tmp` می‌نویسد چون `/app` برای کاربر غیر root قابل‌نوشتن نیست (باگی که اجرای واقعی نشان داد). ایمیج از `requirements/prod.lock` (با hash) ساخته می‌شود.

### بازتولید lockfile و Pin ابزارها (P-21، P-22)
`cd backend && bash requirements/compile.sh [--clean]` — uv دقیقاً طبق `requirements/uv.txt` (فقط ابزار توسعه). نصب: `pip install --require-hashes -r requirements/dev.lock`. در CI، Actionها به SHA کامل pin شده‌اند (تگ در comment) و gitleaks با نسخه + sha256؛ ارتقا فقط با تأیید مالک و بررسی مجدد امضا/checksum.

