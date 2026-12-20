import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// مرز باریک روی ذخیرهٔ امن تا تست‌ها بدون افزونهٔ native و بدون ابزار تست جدید انجام شوند.
abstract class SecureKeyValue {
  Future<String?> read(String key);
  Future<void> write(String key, String value);
  Future<void> delete(String key);
}

/// پیاده‌سازی واقعی روی `flutter_secure_storage` (P-30).
///
/// - iOS: Keychain با `first_unlock_this_device`: پس از اولین باز شدن قفل دستگاه برای refresh
///   پس‌زمینه در دسترس است، و به دستگاه دیگر (backup/iCloud/انتقال) منتقل نمی‌شود.
///   Trade-off: `unlocked` (پیش‌فرض افزونه) امن‌تر ولی refresh پس‌زمینه با قفل صفحه شکست می‌خورد.
/// - Android: Keystore (پیش‌فرض افزونه)؛ `allowBackup=false` و قواعد
///   `backup_rules.xml` / `data_extraction_rules.xml` فایل‌های SharedPreferences افزونه را
///   از backup ابری و device-transfer حذف می‌کنند (پروژهٔ `android/`، ر.ک. گزارش M2.7).
class PluginSecureKeyValue implements SecureKeyValue {
  PluginSecureKeyValue([FlutterSecureStorage? storage])
      : _s = storage ??
            const FlutterSecureStorage(
              iOptions: IOSOptions(accessibility: KeychainAccessibility.first_unlock_this_device),
            );
  final FlutterSecureStorage _s;

  @override
  Future<String?> read(String key) => _s.read(key: key);
  @override
  Future<void> write(String key, String value) => _s.write(key: key, value: value);
  @override
  Future<void> delete(String key) => _s.delete(key: key);
}
