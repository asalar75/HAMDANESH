import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/app/providers.dart';
import 'package:hamdanesh/app/session.dart';
import 'package:hamdanesh/core/auth/token_store.dart';
import 'package:hamdanesh/core/network/api_client.dart';
import 'package:hamdanesh/core/network/api_exception.dart';

/// `GET /me` تا زمانی که تست آن را کامل کند معلق می‌ماند (کنترل قطعی، بدون sleep).
class PendingApi implements ApiClient {
  final Completer<Json> response = Completer<Json>();
  int gets = 0;
  @override
  Future<Json> get(String path, {CancelToken? cancel}) {
    gets++;
    return response.future;
  }

  @override
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel}) =>
      throw UnimplementedError();
  @override
  Future<Json> patch(String path, Json body, {CancelToken? cancel}) => throw UnimplementedError();
}

const profileJson = {
  'id': '00000000-0000-4000-8000-000000000000',
  'display_name': 'کاربر آزمایشی',
  'locale': 'fa',
  'timezone': 'Asia/Tehran',
};

Future<void> drain() async {
  // چند نوبت صف رویداد؛ همهٔ microtaskهای معلق بین هر نوبت اجرا می‌شوند.
  for (var i = 0; i < 3; i++) {
    await Future<void>.delayed(Duration.zero);
  }
}

void main() {
  test('dispose while validation is pending: late completion causes no update or uncaught error',
      () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'A', refresh: 'R');
    final api = PendingApi();
    final errors = <Object>[];

    await runZonedGuarded(() async {
      final container = ProviderContainer(overrides: [
        tokenStoreProvider.overrideWithValue(store),
        apiClientProvider.overrideWithValue(api),
      ]);
      expect(container.read(sessionProvider).status, SessionStatus.checking);
      await drain();
      expect(api.gets, 1); // _validate در انتظار /me است
      container.dispose();
      api.response.complete(profileJson); // تکمیل دیررس پس از dispose
      await drain();
    }, (e, s) => errors.add(e));

    expect(errors, isEmpty);
    expect(store.refreshToken, 'R'); // dispose نشست را پاک نکرد
  });

  test('dispose while validation is pending, late 401: no clear, no uncaught error', () async {
    final store = InMemoryTokenStore();
    await store.save(access: 'A', refresh: 'R');
    final api = PendingApi();
    final errors = <Object>[];

    await runZonedGuarded(() async {
      final container = ProviderContainer(overrides: [
        tokenStoreProvider.overrideWithValue(store),
        apiClientProvider.overrideWithValue(api),
      ]);
      container.read(sessionProvider);
      await drain();
      container.dispose();
      api.response.completeError(const ApiException(status: 401, code: 'unauthenticated'));
      await drain();
    }, (e, s) => errors.add(e));

    expect(errors, isEmpty);
    expect(store.refreshToken, 'R'); // کنترلر dispose‌شده توکن را پاک نمی‌کند
  });
}
