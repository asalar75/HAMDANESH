/// ذخیرهٔ توکن.
///
/// ⚠️ نیاز قطعی (SECURITY.md §8): Keychain/Keystore. بستهٔ `flutter_secure_storage` (P-30) هنوز
/// **تأیید نشده**؛ پیاده‌سازی فعلی [InMemoryTokenStore] ناپایدار است (با بستن اپ پاک می‌شود)
/// و **جایگزین ذخیرهٔ امن نیست**. پس از تأیید P-30 فقط یک پیاده‌سازی دیگر از این interface اضافه می‌شود.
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
