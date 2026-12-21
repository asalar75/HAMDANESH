import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/core/auth/token_store.dart';
import 'package:hamdanesh/core/network/api_client.dart';
import 'package:hamdanesh/core/network/api_exception.dart';
import 'package:hamdanesh/core/network/transport.dart';

HttpApiClient make(Transport t, TokenStore s, {SessionEndedCallback? onEnded}) => HttpApiClient(
    baseUrl: Uri.parse('http://test.invalid'),
    tokens: s,
    transport: t,
    acceptLanguage: () => 'fa',
    timeout: const Duration(seconds: 5),
    getRetryDelay: Duration.zero,
    onSessionEnded: onEnded);

RawResponse ok(Object data) => RawResponse(200, jsonEncode({'data': data}));
const expired = RawResponse(401, '{"error":{"code":"token_expired"}}');
const rejected = RawResponse(401, '{"error":{"code":"invalid_refresh_token"}}');

/// سقف انتظار هر نقطهٔ هماهنگی: اگر رفتار موردنظر رخ ندهد، تست با TimeoutException (قابل‌تشخیص) شکست می‌خورد،
/// نه با گیر کردن تا timeout کل تست.
const waitLimit = Duration(seconds: 5);

bool isRefresh(RawRequest r) => r.uri.path.endsWith('/auth/token/refresh');

/// TokenStore که `clear()` آن شکست می‌خورد (پاک‌سازی امن تأیید نمی‌شود).
class ClearFailsStore extends InMemoryTokenStore {
  @override
  Future<void> clear() async {
    await super.clear();
    throw StateError('Secure token cleanup failed');
  }
}

void main() {
  test('C3 race: logout while refresh is in flight => late refresh does not re-save tokens',
      () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    final refreshStarted = Completer<void>();
    final release = Completer<RawResponse>();
    final c = make((r) async {
      if (isRefresh(r)) {
        refreshStarted.complete();
        return release.future;
      }
      return expired;
    }, store);

    final request = c.get('/a');
    final outcome = expectLater(request, throwsA(isA<ApiException>()));
    await refreshStarted.future.timeout(waitLimit); // refresh در پرواز است
    await store.clear(); // logout
    release.complete(ok({'access_token': 'new', 'refresh_token': 'r2', 'expires_in': 900}));

    await outcome;
    expect(store.accessToken, isNull);
    expect(store.refreshToken, isNull);
  });

  test('C3 order 2: refresh completes first, logout afterwards => signed out', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    final c = make((r) async {
      if (isRefresh(r)) {
        return ok({'access_token': 'new', 'refresh_token': 'r2', 'expires_in': 900});
      }
      return r.headers['Authorization'] == 'Bearer new' ? ok({'k': 1}) : expired;
    }, store);
    await c.get('/a');
    expect(store.accessToken, 'new');
    await store.clear();
    expect(store.accessToken, isNull);
    expect(store.refreshToken, isNull);
  });

  test('C3: clear() failure after definitive refresh rejection is a session error, not network_error',
      () async {
    final store = ClearFailsStore();
    await store.save(access: 'old', refresh: 'r1');
    var refreshCalls = 0;
    bool? cleanupFlag;
    final c = make((r) async {
      if (isRefresh(r)) {
        refreshCalls++;
        return rejected;
      }
      return expired;
    }, store, onEnded: ({required bool cleanupFailed}) => cleanupFlag = cleanupFailed);

    await expectLater(c.get('/a'), throwsA(isA<SessionCleanupException>()));
    expect(refreshCalls, 1); // retry شبکه‌ای انجام نشد
    expect(cleanupFlag, isTrue);
    expect(store.accessToken, isNull); // حافظه پاک است (fail-closed)
  });

  test('C3: save() cleanup failure during refresh surfaces SessionCleanupException', () async {
    final seeded = _Seeded(access: 'old', refresh: 'r1');
    bool? cleanupFlag;
    final c = make((r) async {
      if (isRefresh(r)) {
        return ok({'access_token': 'new', 'refresh_token': 'r2', 'expires_in': 900});
      }
      return expired;
    }, seeded, onEnded: ({required bool cleanupFailed}) => cleanupFlag = cleanupFailed);

    await expectLater(c.get('/a'), throwsA(isA<SessionCleanupException>()));
    expect(cleanupFlag, isTrue);
    expect(seeded.accessToken, isNull);
  });

  test('C3: stale refresh rejection after logout + NEW login does not clear the new session',
      () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    final refreshStarted = Completer<void>();
    final release = Completer<RawResponse>();
    var notified = false;
    final c = make((r) async {
      if (isRefresh(r)) {
        refreshStarted.complete();
        return release.future;
      }
      return expired;
    }, store, onEnded: ({required bool cleanupFailed}) => notified = true);

    final request = c.get('/a');
    final outcome = expectLater(request, throwsA(isA<ApiException>()));
    await refreshStarted.future.timeout(waitLimit);
    await store.clear(); // logout
    await store.save(access: 'A2', refresh: 'R2'); // ورود دوباره (نشست جدید)
    release.complete(rejected); // رد دیررس refresh قدیمی

    await outcome;
    expect(store.accessToken, 'A2');
    expect(store.refreshToken, 'R2');
    expect(notified, isFalse);
  });

  test('session replacement: late SUCCESSFUL refresh of session A never overwrites session B',
      () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'oldA', refresh: 'rA');
    final refreshStarted = Completer<void>();
    final release = Completer<RawResponse>();
    var notified = false;
    final c = make((r) async {
      if (isRefresh(r)) {
        refreshStarted.complete();
        return release.future;
      }
      return expired;
    }, store, onEnded: ({required bool cleanupFailed}) => notified = true);

    final outcome = expectLater(c.get('/a'), throwsA(isA<ApiException>()));
    await refreshStarted.future.timeout(waitLimit);
    await store.clear(); // logout A
    await store.save(access: 'A2', refresh: 'R2'); // نشست B
    release.complete(ok({'access_token': 'newA', 'refresh_token': 'rA2', 'expires_in': 900}));

    await outcome;
    expect(store.accessToken, 'A2');
    expect(store.refreshToken, 'R2'); // توکن‌های A هرگز ذخیره نشدند
    expect(notified, isFalse);
  });

  test('request isolation at session boundary (R4): B request awaits A refresh, gets one extra 401, '
      'no A token leaks to B', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'oldA', refresh: 'rA');
    final refreshStarted = Completer<void>();
    final release = Completer<RawResponse>();
    final bServed = Completer<void>();
    final authHeaders = <String?>[];
    var refreshCalls = 0;
    final c = make((r) async {
      if (isRefresh(r)) {
        refreshCalls++;
        refreshStarted.complete();
        return release.future;
      }
      authHeaders.add(r.headers['Authorization']);
      if (r.uri.path == '/b' && !bServed.isCompleted) bServed.complete();
      return expired;
    }, store);

    final aOutcome = expectLater(c.get('/a'), throwsA(isA<ApiException>()));
    await refreshStarted.future.timeout(waitLimit);
    await store.clear();
    await store.save(access: 'A2', refresh: 'R2'); // نشست B
    final bRequest = c.get('/b');
    final bOutcome = expectLater(
        bRequest, throwsA(isA<ApiException>().having((e) => e.status, 'status', 401)));
    await bServed.future.timeout(waitLimit);
    await Future<void>.delayed(Duration.zero); // ۴۰۱ مصرف و به refresh در پرواز پیوست می‌شود
    release.complete(ok({'access_token': 'newA', 'refresh_token': 'rA2', 'expires_in': 900}));

    await aOutcome;
    await bOutcome;
    expect(refreshCalls, 1); // refresh تک‌پروازی A برای B دوباره استفاده شد (R4)
    expect(store.accessToken, 'A2');
    expect(store.refreshToken, 'R2');
    expect(authHeaders.contains('Bearer newA'), isFalse); // توکن A به B نشت نکرد
  });

  test('C2: definitive refresh rejection notifies the UI callback (cleanupFailed=false)', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    final calls = <bool>[];
    final c = make((r) async => isRefresh(r) ? rejected : expired, store,
        onEnded: ({required bool cleanupFailed}) => calls.add(cleanupFailed));
    await expectLater(c.get('/a'), throwsA(isA<ApiException>()));
    expect(calls, [false]);
    expect(store.refreshToken, isNull);
  });

  test('C2: refresh network failure does NOT notify session end and keeps tokens', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    var notified = false;
    final c = make((r) async {
      if (isRefresh(r)) throw Exception('offline');
      return expired;
    }, store, onEnded: ({required bool cleanupFailed}) => notified = true);
    await expectLater(c.get('/a'), throwsA(isA<ApiException>()));
    expect(notified, isFalse);
    expect(store.refreshToken, 'r1');
  });

  test('regression: successful refresh still saves rotated tokens and retries once', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    var calls = 0;
    final c = make((r) async {
      calls++;
      if (isRefresh(r)) {
        return ok({'access_token': 'new', 'refresh_token': 'r2', 'expires_in': 900});
      }
      return r.headers['Authorization'] == 'Bearer new' ? ok({'k': 1}) : expired;
    }, store);
    expect(await c.get('/a'), {'k': 1});
    expect(calls, 3);
    expect(store.refreshToken, 'r2');
  });
}

/// TokenStore با مقدار اولیه که `save()` آن شکست پاک‌سازی می‌دهد.
class _Seeded implements TokenStore {
  _Seeded({required String access, required String refresh})
      : _a = access,
        _r = refresh;
  String? _a;
  String? _r;
  @override
  String? get accessToken => _a;
  @override
  String? get refreshToken => _r;
  @override
  Future<void> save({required String access, required String refresh}) async {
    _a = null;
    _r = null;
    throw StateError('Secure token cleanup failed');
  }

  @override
  Future<void> clear() async {
    _a = null;
    _r = null;
  }
}
