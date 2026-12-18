# mobile — اسکلت Flutter (M2.7)

**وضعیت اعتبارسنجی: اجرا نشده.** در محیط عامل Flutter/Dart و pub.dev در دسترس نبود؛ `flutter pub get/analyze/test` هنوز اجرا نشده و `pubspec.lock` وجود ندارد. جزئیات: `docs/reports/PHASE-02-M2.7-REPORT.md`.

```
flutter pub get && flutter gen-l10n && flutter analyze && flutter test
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000 --dart-define=USE_FAKE_OTP=true  # Fake فقط با opt-in؛ پیش‌فرض false
```
OTP ساختگی: کد `000000` (فقط Fake؛ OQ-SMS باز). ذخیرهٔ توکن فعلاً فقط حافظه (P-30 تأییدنشده).
