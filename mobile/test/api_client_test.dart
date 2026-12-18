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

  test('PERF-16: cancelled caller gets CancelledException', () async {
    final c = make((r) async => ok({}), InMemoryTokenStore());
    final t = CancelToken()..cancel();
    await expectLater(c.get('/x', cancel: t), throwsA(isA<CancelledException>()));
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

  test('error code parsed from error envelope', () async {
    final c = make((r) async => const RawResponse(403, '{"error":{"code":"account_restricted"}}'),
        InMemoryTokenStore());
    await expectLater(c.get('/x'),
        throwsA(isA<ApiException>().having((e) => e.code, 'code', 'account_restricted')));
  });
}
