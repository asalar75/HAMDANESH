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
    String? a;
    String? r;
    var readFailed = false;
    try {
      a = await kv.read(accessKey);
      r = await kv.read(refreshKey);
    } catch (_) {
      // خطای خواندن (مثلاً کلید Keystore نامعتبر پس از restore) ⇒ نشست نامعتبر.
      readFailed = true;
    }

    if (!readFailed && a != null && r != null && a.isNotEmpty && r.isNotEmpty) {
      s._a = a;
      s._r = r;
      return s;
    }

    // جفت ناقص یا خطای خواندن: هر دو کلید باید مستقل پاک شوند.
    // اگر پاک‌سازی native قابل تأیید نباشد، از راه‌اندازی بی‌صدا با وضعیت مبهم خودداری می‌کنیم.
    if (readFailed || a != null || r != null) {
      try {
        await s._wipe();
      } catch (_) {
        throw StateError('Secure token cleanup failed; refusing to initialize session.');
      }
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
      } catch (_) {
        throw StateError('Secure token cleanup failed; session remains signed out in memory.');
      }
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
    // هر دو حذف مستقل اجرا می‌شوند؛ شکست حذف access مانع تلاش برای refresh نیست.
    var failed = false;
    try {
      await _kv.delete(accessKey);
    } catch (_) {
      failed = true;
    }
    try {
      await _kv.delete(refreshKey);
    } catch (_) {
      failed = true;
    }
    if (failed) {
      // علت native عمداً منتشر/لاگ نمی‌شود تا هیچ دادهٔ حساس احتمالی افشا نشود.
      throw StateError('Secure token cleanup failed; native storage may retain stale credentials.');
    }
  }

  @override
  String toString() => 'SecureTokenStore(hasSession: ${_a != null})';
}
