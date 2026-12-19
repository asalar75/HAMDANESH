import 'dart:ui';

import 'package:flutter_riverpod/flutter_riverpod.dart';

/// P-16: انتخاب ذخیره‌شدهٔ کاربر > زبان دستگاه > fa. (ذخیرهٔ پایدار انتخاب در M2.7 پیاده نشده؛
/// تا آن زمان فقط در حافظه.) زبان ناشناخته ⇒ fa.
const supportedLanguageCodes = ['fa', 'en'];

Locale resolveLocale({String? userChoice, String? deviceLanguage}) {
  for (final c in [userChoice, deviceLanguage]) {
    if (c != null && supportedLanguageCodes.contains(c)) return Locale(c);
  }
  return const Locale('fa');
}

/// زبان دستگاه؛ برای تست‌پذیری قابل override است.
final deviceLanguageProvider =
    Provider<String?>((_) => PlatformDispatcher.instance.locale.languageCode);

class LocaleController extends Notifier<Locale> {
  @override
  Locale build() => resolveLocale(deviceLanguage: ref.read(deviceLanguageProvider));

  void choose(String code) => state = resolveLocale(userChoice: code);
}

final localeProvider = NotifierProvider<LocaleController, Locale>(LocaleController.new);
