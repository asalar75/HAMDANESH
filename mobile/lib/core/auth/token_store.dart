/// ذخیرهٔ توکن (interface ثابت).
///
/// - `SecureTokenStore` (P-30؛ Keychain/Keystore از طریق `flutter_secure_storage`) پیاده‌سازی
///   production است و در `main.dart` تزریق می‌شود.
/// - [InMemoryTokenStore] فقط برای تست/پیش‌فرض Provider است؛ ناپایدار و **غیر production**.
/// پاک‌سازی نشست در ذخیرهٔ امن تأیید نشد (نه خطای شبکه). پیام/مقدار توکن ندارد.
class SessionCleanupException implements Exception {
  const SessionCleanupException();
  @override
  String toString() => 'SessionCleanupException';
}

/// ذخیرهٔ توکن به‌خاطر `clear()` هم‌زمان (logout) انجام نشد؛ نشست زنده نمی‌شود.
class SessionSupersededException implements Exception {
  const SessionSupersededException();
  @override
  String toString() => 'SessionSupersededException';
}

abstract class TokenStore {
  String? get accessToken;
  String? get refreshToken;
  Future<void> save({required String access, required String refresh});
  Future<void> clear();
}

class InMemoryTokenStore implements TokenStore {
  String? _a;
  String? _r;
  @override
  String? get accessToken => _a;
  @override
  String? get refreshToken => _r;
  @override
  Future<void> save({required String access, required String refresh}) async {
    _a = access;
    _r = refresh;
  }

  @override
  Future<void> clear() async {
    _a = null;
    _r = null;
  }
}
