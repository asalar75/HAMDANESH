import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/auth/token_store.dart';
import '../core/network/api_exception.dart';
import '../features/profile/presentation/profile_controller.dart';
import 'providers.dart';

enum SessionStatus { checking, signedIn, signedOut }

class SessionState {
  const SessionState(this.status, {this.cleanupFailed = false});

  final SessionStatus status;

  /// پاک‌سازی ذخیرهٔ امن تأیید نشده است (نشست در حافظه بسته شده، ولی ادعای «بسته‌شدن امن» نمی‌شود).
  final bool cleanupFailed;
}

/// دروازهٔ نشست (C1/C2).
///
/// - startup: اگر جفت توکن در `TokenStore` نباشد ⇒ signedOut. اگر باشد، وجود رشته معادل اعتبار
///   نیست: اعتبار با همان `GET /me` (که ۴۰۱ را با refresh تک‌پروازی می‌پوشاند) سنجیده می‌شود.
/// - ۴۰۱/۴۰۳ قطعی ⇒ پاک‌سازی و signedOut. خطای شبکه/timeout/۵xx ⇒ **logout نمی‌شود** (توکن‌ها
///   حفظ می‌شوند)؛ کاربر در صفحهٔ پروفایل خطای اتصال و «تلاش دوباره» می‌بیند (رفتار آفلاین).
class SessionController extends Notifier<SessionState> {
  bool _disposed = false;

  @override
  SessionState build() {
    ref.onDispose(() => _disposed = true);
    final t = ref.read(tokenStoreProvider);
    if (t.accessToken == null || t.refreshToken == null) {
      return const SessionState(SessionStatus.signedOut);
    }
    Future<void>.microtask(_validate);
    return const SessionState(SessionStatus.checking);
  }

  Future<void> _validate() async {
    try {
      await ref.read(profileProvider.future);
      if (_disposed || state.status != SessionStatus.checking) return;
      state = const SessionState(SessionStatus.signedIn);
    } on ApiException catch (e) {
      if (_disposed || state.status != SessionStatus.checking) return;
      if (e.status == 401 || e.status == 403) {
        await _clearAndEnd();
      } else {
        state = const SessionState(SessionStatus.signedIn); // آفلاین/۵xx: logout نیست
      }
    } on SessionCleanupException {
      // پاک‌سازی ناموفق (کلاینت حافظه را پاک کرده و قبلاً اعلان داده است): fail-closed.
      if (_disposed || state.status != SessionStatus.checking) return;
      sessionEnded(cleanupFailed: true);
    } catch (_) {
      // خطای نامشخص (مثلاً پاسخ نامعتبر سرور): نشست احتمالاً معتبر را پاک نمی‌کنیم؛
      // صفحهٔ پروفایل خطای عمومی و «تلاش دوباره» را نشان می‌دهد.
      if (_disposed || state.status != SessionStatus.checking) return;
      state = const SessionState(SessionStatus.signedIn);
    }
  }

  Future<void> _clearAndEnd() async {
    var cleanupFailed = false;
    try {
      await ref.read(tokenStoreProvider).clear();
    } catch (_) {
      cleanupFailed = true;
    }
    sessionEnded(cleanupFailed: cleanupFailed);
  }

  /// ورود موفق (پس از verify OTP). دادهٔ کاربر قبلی هرگز نمایش داده نمی‌شود.
  void signedIn() {
    ref.invalidate(profileProvider);
    state = const SessionState(SessionStatus.signedIn);
  }

  /// پایان قطعی نشست (از `ApiClient` یا `signOut`).
  void sessionEnded({bool cleanupFailed = false}) {
    if (_disposed) return;
    ref.invalidate(profileProvider);
    state = SessionState(SessionStatus.signedOut, cleanupFailed: cleanupFailed);
  }

  /// خروج: await می‌شود و خطای پاک‌سازی پنهان نمی‌شود (cleanupFailed در state).
  Future<void> signOut() async {
    var cleanupFailed = false;
    try {
      await ref.read(authRepositoryProvider).signOut();
    } catch (_) {
      cleanupFailed = true;
    }
    sessionEnded(cleanupFailed: cleanupFailed);
  }
}

final sessionProvider = NotifierProvider<SessionController, SessionState>(SessionController.new);
