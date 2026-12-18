import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:hamdanesh/core/locale/locale_controller.dart';

void main() {
  test('P-16 precedence: user choice > device > fa; unknown -> fa', () {
    expect(resolveLocale(userChoice: 'en', deviceLanguage: 'fa'), const Locale('en'));
    expect(resolveLocale(deviceLanguage: 'en'), const Locale('en'));
    expect(resolveLocale(deviceLanguage: 'de'), const Locale('fa'));
    expect(resolveLocale(userChoice: 'xx', deviceLanguage: 'en'), const Locale('en'));
    expect(resolveLocale(), const Locale('fa'));
  });
}
