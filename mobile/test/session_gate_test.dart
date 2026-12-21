import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/app/app.dart';
import 'package:hamdanesh/app/providers.dart';
import 'package:hamdanesh/core/auth/token_store.dart';
import 'package:hamdanesh/core/locale/locale_controller.dart';
import 'package:hamdanesh/core/network/api_client.dart';
import 'package:hamdanesh/core/network/api_exception.dart';
import 'package:hamdanesh/core/network/transport.dart';
import 'package:hamdanesh/features/auth/data/auth_repository.dart';

const profileJson = {
  'id': '00000000-0000-4000-8000-000000000000',
  'display_name': 'کاربر آزمایشی',
  'locale': 'fa',
  'timezone': 'Asia/Tehran',
};

/// ApiClient ساختگی برای `GET /me`.
class FakeApi implements ApiClient {
  FakeApi(this.onGet);
  final Future<Json> Function() onGet;
  int gets = 0;
  @override
  Future<Json> get(String path, {CancelToken? cancel}) {
    gets++;
    return onGet();
  }

  @override
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel}) =>
      throw UnimplementedError();
  @override
  Future<Json> patch(String path, Json body, {CancelToken? cancel}) => throw UnimplementedError();
}

/// store که پاک‌سازی آن شکست می‌خورد (حافظه پاک می‌شود، ذخیرهٔ امن تأیید نمی‌شود).
class ClearFailsStore extends InMemoryTokenStore {
  @override
  Future<void> clear() async {
    await super.clear();
    throw StateError('Secure token cleanup failed');
  }
}

Future<TokenStore> seeded({bool withSession = true, TokenStore? base}) async {
  final s = base ?? InMemoryTokenStore();
  if (withSession) await s.save(access: 'A', refresh: 'R');
  return s;
}

Widget app(TokenStore store, {ApiClient? api, Transport? transport}) => ProviderScope(
      overrides: [
        deviceLanguageProvider.overrideWithValue('fa'),
        tokenStoreProvider.overrideWithValue(store),
        if (api != null) apiClientProvider.overrideWithValue(api),
        if (transport != null) transportProvider.overrideWithValue(transport),
        authRepositoryProvider.overrideWith((ref) => FakeAuthRepository(ref.watch(tokenStoreProvider))),
      ],
      child: const HamDaneshApp(),
    );

void main() {
  testWidgets('C1: no stored token => Login', (t) async {
    final store = await seeded(withSession: false);
    final api = FakeApi(() async => profileJson);
    await t.pumpWidget(app(store, api: api));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsOneWidget);
    expect(api.gets, 0); // بدون توکن، درخواستی ارسال نمی‌شود
  });

  testWidgets('C1: stored token + valid /me => Profile (session restored)', (t) async {
    final store = await seeded();
    await t.pumpWidget(app(store, api: FakeApi(() async => profileJson)));
    await t.pumpAndSettle();
    expect(find.text('پروفایل من'), findsOneWidget);
    expect(find.text('کاربر آزمایشی'), findsOneWidget);
    expect(find.text('ورود با موبایل'), findsNothing);
  });

  testWidgets('C1: stored token but server says 401/403 => Login and tokens cleared', (t) async {
    final store = await seeded();
    await t.pumpWidget(app(store,
        api: FakeApi(() async => throw const ApiException(status: 401, code: 'unauthenticated'))));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsOneWidget);
    expect(store.accessToken, isNull);
    expect(store.refreshToken, isNull);
  });

  testWidgets('C1: network error at startup is NOT a logout (tokens kept, retry offered)',
      (t) async {
    final store = await seeded();
    await t.pumpWidget(app(store,
        api: FakeApi(() async => throw const ApiException(status: 0, code: 'network_error'))));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsNothing);
    expect(find.text('پروفایل من'), findsOneWidget);
    expect(find.text('اتصال برقرار نشد.'), findsOneWidget);
    expect(find.text('تلاش دوباره'), findsOneWidget);
    expect(store.refreshToken, 'R');
  });

  testWidgets('C2: logout success => Login, tokens cleared, no warning', (t) async {
    final store = await seeded();
    await t.pumpWidget(app(store, api: FakeApi(() async => profileJson)));
    await t.pumpAndSettle();
    await t.tap(find.text('خروج'));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsOneWidget);
    expect(store.accessToken, isNull);
    expect(find.textContaining('پاک‌سازی امن'), findsNothing);
  });

  testWidgets('C2: logout where secure cleanup fails => Login WITH visible warning (not hidden)',
      (t) async {
    final store = await seeded(base: ClearFailsStore());
    await t.pumpWidget(app(store, api: FakeApi(() async => profileJson)));
    await t.pumpAndSettle();
    await t.tap(find.text('خروج'));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsOneWidget);
    expect(find.textContaining('پاک‌سازی امن'), findsOneWidget);
    expect(store.accessToken, isNull); // در حافظه بسته شده
  });

  testWidgets('C2: definitive refresh rejection mid-session => UI moves to Login', (t) async {
    final store = await seeded();
    var meCalls = 0;
    await t.pumpWidget(app(store, transport: (r) async {
      if (r.uri.path.endsWith('/auth/token/refresh')) {
        return const RawResponse(401, '{"error":{"code":"invalid_refresh_token"}}');
      }
      meCalls++;
      return meCalls == 1
          ? RawResponse(200, jsonEncode({'data': profileJson}))
          : const RawResponse(401, '{"error":{"code":"token_expired"}}');
    }));
    await t.pumpAndSettle();
    expect(find.text('پروفایل من'), findsOneWidget); // شروع موفق

    // درخواست بعدی (تلاش دوباره/بارگذاری مجدد) ۴۰۱ می‌گیرد و refresh قطعاً رد می‌شود.
    final container = ProviderScope.containerOf(t.element(find.byType(HamDaneshApp)));
    // ignore: unawaited_futures
    container.read(apiClientProvider).get('/api/v1/me').catchError((Object _) => <String, dynamic>{});
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsOneWidget);
    expect(store.refreshToken, isNull);
  });

  testWidgets('C1: 5xx at startup keeps the session; manual retry then succeeds', (t) async {
    final store = await seeded();
    var fail = true;
    final api = FakeApi(() async {
      if (fail) throw const ApiException(status: 503, code: 'unavailable');
      return profileJson;
    });
    await t.pumpWidget(app(store, api: api));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsNothing);
    expect(find.text('تلاش دوباره'), findsOneWidget);
    expect(store.refreshToken, 'R');

    fail = false;
    await t.tap(find.text('تلاش دوباره'));
    await t.pumpAndSettle();
    expect(find.text('کاربر آزمایشی'), findsOneWidget);
    expect(find.text('ورود با موبایل'), findsNothing);
  });

  testWidgets('C1: unknown (non-API) error at startup does not wipe a possibly valid session',
      (t) async {
    final store = await seeded();
    await t.pumpWidget(app(store, api: FakeApi(() async => throw const FormatException('bad'))));
    await t.pumpAndSettle();
    expect(find.text('ورود با موبایل'), findsNothing);
    expect(find.text('خطایی رخ داد.'), findsOneWidget);
    expect(store.refreshToken, 'R');
  });

  testWidgets('C1/C2: login after logout never shows the previous user profile', (t) async {
    final store = await seeded();
    var name = 'کاربر اول';
    await t.pumpWidget(app(store,
        api: FakeApi(() async => {...profileJson, 'display_name': name})));
    await t.pumpAndSettle();
    expect(find.text('کاربر اول'), findsOneWidget);
    await t.tap(find.text('خروج'));
    await t.pumpAndSettle();
    expect(find.text('کاربر اول'), findsNothing);

    name = 'کاربر دوم'; // کاربر دیگری وارد می‌شود
    await t.enterText(find.byType(TextField).first, '09120000000');
    await t.tap(find.text('دریافت کد'));
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).last, '000000');
    await t.tap(find.text('تأیید و ورود'));
    await t.pumpAndSettle();
    expect(find.text('کاربر دوم'), findsOneWidget);
    expect(find.text('کاربر اول'), findsNothing);
  });
}
