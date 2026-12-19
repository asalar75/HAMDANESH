import 'secure_key_value.dart';
import 'token_store.dart';

/// [TokenStore] پایدار و امن (P-30). interface بدون تغییر است: getterها هم‌زمان‌اند، پس
/// مقادیر در حافظهٔ فرایند cache می‌شوند و فقط پس از موفقیت نوشتن امن به‌روز می‌شوند.
/// توکن هرگز در SharedPreferences/فایل/لاگ نوشته نمی‌شود و `toString` مقدار ندارد.
class SecureTokenStore implements TokenStore {
  SecureTokenStore._(this._kv);

  static const accessKey = 'hd.auth.access';
  static const refreshKey = 'hd.auth.refresh';

  final SecureKeyValue _kv;
  String? _a;
  String? _r;

  /// بارگذاری اولیه (پس از kill/restart). هر خطای خواندن (مثلاً کلید Keystore باطل پس از
  /// restore/backup) ⇒ نشست نامعتبر؛ مقادیر ناقص پاک می‌شود و کاربر باید دوباره وارد شود.
  static Future<SecureTokenStore> create(SecureKeyValue kv) async {
    final s = SecureTokenStore._(kv);
    try {
      final a = await kv.read(accessKey);
      final r = await kv.read(refreshKey);
      if (a != null && r != null && a.isNotEmpty && r.isNotEmpty) {
        s._a = a;
        s._r = r;
      } else if (a != null || r != null) {
        await s._wipe(); // جفت ناقص ⇒ نامعتبر
      }
    } catch (_) {
      s._a = null;
      s._r = null;
      try {
        await s._wipe();
      } catch (_) {}
    }
    return s;
  }

  @override
  String? get accessToken => _a;
  @override
  String? get refreshToken => _r;

  @override
  Future<void> save({required String access, required String refresh}) async {
    try {
      await _kv.write(accessKey, access);
      await _kv.write(refreshKey, refresh);
    } catch (_) {
      // وضعیت نیمه‌نوشته ممنوع: نشست پاک می‌شود و خطا بالا می‌رود (بدون درج مقدار).
      _a = null;
      _r = null;
      try {
        await _wipe();
      } catch (_) {}
      rethrow;
    }
    _a = access;
    _r = refresh;
  }

  @override
  Future<void> clear() async {
    _a = null; // ابتدا حافظه؛ حتی اگر حذف native خطا دهد، توکن دیگر استفاده نمی‌شود
    _r = null;
    await _wipe();
  }

  Future<void> _wipe() async {
    await _kv.delete(accessKey);
    await _kv.delete(refreshKey);
  }

  @override
  String toString() => 'SecureTokenStore(hasSession: ${_a != null})';
}
