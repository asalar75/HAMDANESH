import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app/app.dart';
import 'app/providers.dart';
import 'core/auth/secure_key_value.dart';
import 'core/auth/secure_token_store.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // P-30: ذخیرهٔ امن؛ تست‌ها همچنان `InMemoryTokenStore` را override می‌کنند.
  final tokens = await SecureTokenStore.create(PluginSecureKeyValue());
  runApp(ProviderScope(
    overrides: [tokenStoreProvider.overrideWithValue(tokens)],
    child: const HamDaneshApp(),
  ));
}
