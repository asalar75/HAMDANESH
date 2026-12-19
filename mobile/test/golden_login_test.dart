import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/app/app.dart';

// Golden RTL: baseline هنوز تولید نشده (Flutter در sandbox نبود). با
// `flutter test --update-goldens test/golden_login_test.dart` تولید و سپس کامیت شود.
void main() {
  testWidgets('login page RTL golden', (t) async {
    await t.pumpWidget(const ProviderScope(child: HamDaneshApp()));
    await t.pumpAndSettle();
    await expectLater(find.byType(MaterialApp), matchesGoldenFile('goldens/login_fa.png'));
  }, skip: !const bool.fromEnvironment('RUN_GOLDEN'));
}
