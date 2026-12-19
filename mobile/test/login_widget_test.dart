import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/app/app.dart';
import 'package:hamdanesh/app/providers.dart';
import 'package:hamdanesh/core/auth/token_store.dart';
import 'package:hamdanesh/core/locale/locale_controller.dart';
import 'package:hamdanesh/core/network/api_client.dart';
import 'package:hamdanesh/core/network/api_exception.dart';
import 'package:hamdanesh/features/auth/data/auth_repository.dart';

class _FakeApi implements ApiClient {
  @override
  Future<Json> get(String path, {CancelToken? cancel}) async => {
        'id': '00000000-0000-4000-8000-000000000000',
        'display_name': 'کاربر آزمایشی',
        'locale': 'fa',
        'timezone': 'Asia/Tehran'
      };
  @override
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel}) =>
      throw const ApiException(status: 0, code: 'network_error');
  @override
  Future<Json> patch(String path, Json body, {CancelToken? cancel}) => throw UnimplementedError();
}

Widget app({String device = 'fa'}) => ProviderScope(overrides: [
      deviceLanguageProvider.overrideWithValue(device),
      tokenStoreProvider.overrideWithValue(InMemoryTokenStore()),
      apiClientProvider.overrideWithValue(_FakeApi()),
      authRepositoryProvider
          .overrideWith((ref) => FakeAuthRepository(ref.watch(tokenStoreProvider))),
    ], child: const HamDaneshApp());

void main() {
  testWidgets('fa is RTL by default and login flow reaches profile (fake OTP)', (t) async {
    await t.pumpWidget(app());
    await t.pumpAndSettle();
    expect(Directionality.of(t.element(find.byType(Scaffold))), TextDirection.rtl);
    expect(find.text('ورود با موبایل'), findsOneWidget);

    await t.enterText(find.byType(TextField).first, '09120000000');
    await t.tap(find.text('دریافت کد'));
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).last, '000000');
    await t.tap(find.text('تأیید و ورود'));
    await t.pumpAndSettle();
    expect(find.text('پروفایل من'), findsOneWidget);
    expect(find.text('کاربر آزمایشی'), findsOneWidget);
  });

  testWidgets('wrong code shows ARB message from error.code', (t) async {
    await t.pumpWidget(app());
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).first, '09120000000');
    await t.tap(find.text('دریافت کد'));
    await t.pumpAndSettle();
    await t.enterText(find.byType(TextField).last, '111111');
    await t.tap(find.text('تأیید و ورود'));
    await t.pumpAndSettle();
    expect(find.text('کد واردشده نادرست است.'), findsOneWidget);
  });

  _deviceEnTest();

  testWidgets('switching to en flips to LTR', (t) async {
    await t.pumpWidget(app());
    await t.pumpAndSettle();
    await t.tap(find.text('English'));
    await t.pumpAndSettle();
    expect(Directionality.of(t.element(find.byType(Scaffold))), TextDirection.ltr);
    expect(find.text('Sign in with mobile'), findsOneWidget);
  });
}

// P-16: بدون انتخاب کاربر، زبان دستگاه مؤثر است (en ⇒ LTR).
void _deviceEnTest() {
  testWidgets('device language en without user choice => LTR', (t) async {
    await t.pumpWidget(app(device: 'en'));
    await t.pumpAndSettle();
    expect(Directionality.of(t.element(find.byType(Scaffold))), TextDirection.ltr);
  });
}
