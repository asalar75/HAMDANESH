# mobile — اسکلت Flutter (M2.7)

**وضعیت اعتبارسنجی:** `pub get / gen-l10n / analyze / test` در CI اختصاصی Flutter (P-32) اجرا و موفق شد؛ `pubspec.lock` اصیل و پروژه‌های native در PR #24 (شاخهٔ `hamdanesh-phase-02-m2.7-native`) ثبت شده‌اند؛ golden baseline، P-31، build iOS و تست دستگاه/emulator باز/NOT RUN است. جزئیات و SHA: `docs/reports/PHASE-02-M2.7-REPORT.md` §۳–۴.

```
flutter pub get && flutter gen-l10n && flutter analyze && flutter test
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000 --dart-define=USE_FAKE_OTP=true  # Fake فقط با opt-in؛ پیش‌فرض false
```
OTP ساختگی: کد `000000` (فقط Fake؛ OQ-SMS باز). ذخیرهٔ توکن: `SecureTokenStore` (P-30؛ `flutter_secure_storage 11.2.0`)؛ پروژه‌های `android/` و `ios/` در PR #24 هستند؛ تست دستگاه هنوز اجرا نشده (NOT RUN). release اندروید فعلاً با کلید debug امضا می‌شود (نه production).
