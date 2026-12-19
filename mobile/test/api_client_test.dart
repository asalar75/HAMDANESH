import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/core/auth/token_store.dart';
import 'package:hamdanesh/core/network/api_client.dart';
import 'package:hamdanesh/core/network/api_exception.dart';
import 'package:hamdanesh/core/network/transport.dart';

HttpApiClient make(Transport t, TokenStore s) => HttpApiClient(
    baseUrl: Uri.parse('http://test.invalid'),
    tokens: s,
    transport: t,
    acceptLanguage: () => 'fa',
    timeout: const Duration(milliseconds: 200),
    getRetryDelay: Duration.zero);

RawResponse ok(Object data) => RawResponse(200, jsonEncode({'data': data}));

void main() {
  test('PERF-03: concurrent identical GETs share one request', () async {
    var calls = 0;
    final c = make((r) async {
      calls++;
      await Future<void>.delayed(const Duration(milliseconds: 20));
      return ok({'a': 1});
    }, InMemoryTokenStore());
    final res = await Future.wait([c.get('/x'), c.get('/x')]);
    expect(calls, 1);
    expect(res[0], res[1]);
  });

  test('PERF-13: GET retried once on network error', () async {
    var calls = 0;
    final c = make((r) async {
      calls++;
      if (calls == 1) throw Exception('boom');
      return ok({});
    }, InMemoryTokenStore());
    await c.get('/x');
    expect(calls, 2);
  });

  test('PERF-13: POST is never retried', () async {
    var calls = 0;
    final c = make((r) async {
      calls++;
      throw Exception('boom');
    }, InMemoryTokenStore());
    await expectLater(c.post('/x', {}), throwsA(isA<ApiException>()));
    expect(calls, 1);
  });

  test('PERF-13: timeout becomes network_error', () async {
    final c = make((r) => Completer<RawResponse>().future, InMemoryTokenStore());
    await expectLater(c.post('/x', {}),
        throwsA(isA<ApiException>().having((e) => e.code, 'code', 'network_error')));
  });

  test('PERF-16: cancelling the only consumer aborts the transport', () async {
    AbortSignal? sig;
    final c = make((r) {
      sig = r.abort;
      return Completer<RawResponse>().future; // هرگز کامل نمی‌شود
    }, InMemoryTokenStore());
    final t = CancelToken();
    final f = c.get('/x', cancel: t);
    await Future<void>.delayed(Duration.zero);
    t.cancel();
    await expectLater(f, throwsA(isA<CancelledException>()));
    expect(sig!.isAborted, isTrue);
  });

  test('PERF-16: cancelling one of two shared GET consumers does not break the other', () async {
    final done = Completer<RawResponse>();
    AbortSignal? sig;
    var calls = 0;
    final c = make((r) {
      calls++;
      sig = r.abort;
      return done.future;
    }, InMemoryTokenStore());
    final t = CancelToken();
    final a = c.get('/x', cancel: t);
    final b = c.get('/x');
    await Future<void>.delayed(Duration.zero);
    t.cancel();
    await expectLater(a, throwsA(isA<CancelledException>()));
    expect(sig!.isAborted, isFalse);
    done.complete(ok({'v': 1}));
    expect(await b, {'v': 1});
    expect(calls, 1);
  });

  test('consumer count: completed consumers do not keep transport alive; last cancel aborts', () async {
    final first = Completer<RawResponse>();
    AbortSignal? sig;
    final c = make((r) {
      sig = r.abort;
      return first.future;
    }, InMemoryTokenStore());
    final t1 = CancelToken();
    final t2 = CancelToken();
    final a = c.get('/x', cancel: t1);
    final b = c.get('/x', cancel: t2);
    final plain = c.get('/x'); // بدون CancelToken
    await Future<void>.delayed(Duration.zero);
    t1.cancel();
    await expectLater(a, throwsA(isA<CancelledException>()));
    expect(sig!.isAborted, isFalse); // b و plain هنوز فعال‌اند
    t2.cancel();
    await expectLater(b, throwsA(isA<CancelledException>()));
    expect(sig!.isAborted, isFalse); // plain هنوز فعال است
    first.complete(ok({'v': 2}));
    expect(await plain, {'v': 2});
  });

  test('consumer count: one finished consumer then last cancel on a new request aborts', () async {
    var n = 0;
    final pending = <Completer<RawResponse>>[];
    AbortSignal? sig;
    final c = make((r) {
      n++;
      sig = r.abort;
      final comp = Completer<RawResponse>();
      pending.add(comp);
      return comp.future;
    }, InMemoryTokenStore());
    final done = c.get('/y');
    await Future<void>.delayed(Duration.zero);
    pending[0].complete(ok({}));
    await done;
    final t = CancelToken();
    final f = c.get('/y', cancel: t); // درخواست تازه، نه مشترک با تکمیل‌شده
    await Future<void>.delayed(Duration.zero);
    expect(n, 2);
    t.cancel();
    await expectLater(f, throwsA(isA<CancelledException>()));
    expect(sig!.isAborted, isTrue);
  });

  test('listener removed from CancelToken after settle (no leak)', () async {
    final c = make((r) async => ok({}), InMemoryTokenStore());
    final t = CancelToken();
    await c.get('/z', cancel: t);
    expect(t.listenerCount, 0);
    t.cancel(); // پس از تکمیل بی‌اثر
  });

  test('token without cancel never blocks completion; listener count stays 0', () async {
    final c = make((r) async => ok({'a': 1}), InMemoryTokenStore());
    final t = CancelToken();
    final f1 = c.get('/z', cancel: t);
    final f2 = c.get('/z');
    await Future.wait([f1, f2]);
    expect(t.listenerCount, 0);
  });

  test('timeout aborts the in-flight transport request before GET retry', () async {
    final signals = <AbortSignal>[];
    var calls = 0;
    final c = make((r) {
      calls++;
      signals.add(r.abort!);
      if (calls == 1) return Completer<RawResponse>().future; // گیر می‌کند
      return Future.value(ok({}));
    }, InMemoryTokenStore());
    await c.get('/x');
    expect(calls, 2);
    expect(signals[0].isAborted, isTrue); // تلاش اول قبل از retry قطع شد
  });

  test('POST timeout aborts request and reports outcome unknown (no retry)', () async {
    late AbortSignal sig;
    var calls = 0;
    final c = make((r) {
      calls++;
      sig = r.abort!;
      return Completer<RawResponse>().future;
    }, InMemoryTokenStore());
    await expectLater(
        c.post('/pay', {}),
        throwsA(isA<ApiException>()
            .having((e) => e.outcomeUnknown, 'outcomeUnknown', isTrue)
            .having((e) => e.code, 'code', 'network_error')));
    expect(calls, 1);
    expect(sig.isAborted, isTrue);
  });

  test('dedupe key isolates sessions: different token => separate request', () async {
    var calls = 0;
    final store = InMemoryTokenStore();
    await store.save(access: 'A', refresh: 'rA');
    final c = make((r) async {
      calls++;
      await Future<void>.delayed(const Duration(milliseconds: 20));
      return ok({'who': r.headers['Authorization']});
    }, store);
    final f1 = c.get('/me');
    await store.save(access: 'B', refresh: 'rB'); // تغییر کاربر
    final f2 = c.get('/me');
    final r = await Future.wait([f1, f2]);
    expect(calls, 2);
    expect(r[0]['who'], 'Bearer A');
    expect(r[1]['who'], 'Bearer B');
  });

  test('401 triggers single-flight refresh then one retry', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    var refreshCalls = 0;
    final c = make((r) async {
      if (r.uri.path.endsWith('/auth/token/refresh')) {
        refreshCalls++;
        return ok({'access_token': 'new', 'refresh_token': 'r2', 'expires_in': 900});
      }
      if (r.headers['Authorization'] == 'Bearer old') {
        return const RawResponse(401, '{"error":{"code":"token_expired"}}');
      }
      return ok({'k': r.uri.path});
    }, store);
    await Future.wait([c.get('/a'), c.get('/b')]);
    expect(refreshCalls, 1);
    expect(store.accessToken, 'new');
  });

  test('refresh rejected (401) clears stored tokens (session ended)', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    final c = make((r) async {
      if (r.uri.path.endsWith('/auth/token/refresh')) {
        return const RawResponse(401, '{"error":{"code":"invalid_refresh_token"}}');
      }
      return const RawResponse(401, '{"error":{"code":"token_expired"}}');
    }, store);
    await expectLater(c.get('/a'), throwsA(isA<ApiException>()));
    expect(store.accessToken, isNull);
    expect(store.refreshToken, isNull);
  });

  test('refresh network failure keeps tokens (not a definitive rejection)', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'old', refresh: 'r1');
    final c = make((r) async {
      if (r.uri.path.endsWith('/auth/token/refresh')) throw Exception('offline');
      return const RawResponse(401, '{"error":{"code":"token_expired"}}');
    }, store);
    await expectLater(c.get('/a'), throwsA(isA<ApiException>()));
    expect(store.refreshToken, 'r1');
  });

  test('error code parsed from error envelope', () async {
    final c = make((r) async => const RawResponse(403, '{"error":{"code":"account_restricted"}}'),
        InMemoryTokenStore());
    await expectLater(c.get('/x'),
        throwsA(isA<ApiException>().having((e) => e.code, 'code', 'account_restricted')));
  });
}
