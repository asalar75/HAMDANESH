import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/auth/token_store.dart';
import '../core/locale/locale_controller.dart';
import '../core/network/api_client.dart';
import '../core/network/transport.dart';
import '../features/auth/data/auth_repository.dart';
import '../features/profile/data/profile_repository.dart';
import 'session.dart';

/// آدرس پایه از `--dart-define=API_BASE_URL=...` (بدون مقدار واقعی در مخزن).
const _baseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://localhost:8000');
// ⚠️ پیش‌فرض false: Fake فقط با opt-in صریح توسعه (`--dart-define=USE_FAKE_OTP=true`).
const _useFakeOtp = bool.fromEnvironment('USE_FAKE_OTP', defaultValue: false);

final tokenStoreProvider = Provider<TokenStore>((_) => InMemoryTokenStore());

/// انتقال شبکه؛ برای تست قابل override است (پیش‌فرض `dart:io` تا تعیین تکلیف P-31).
final transportProvider = Provider<Transport>((_) => ioTransport());

final apiClientProvider = Provider<ApiClient>((ref) => HttpApiClient(
      baseUrl: Uri.parse(_baseUrl),
      tokens: ref.watch(tokenStoreProvider),
      transport: ref.watch(transportProvider),
      acceptLanguage: () => ref.read(localeProvider).languageCode,
      // پایان قطعی نشست (رد refresh) باید در UI دیده شود (C2).
      onSessionEnded: ({required bool cleanupFailed}) =>
          ref.read(sessionProvider.notifier).sessionEnded(cleanupFailed: cleanupFailed),
    ));

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  final tokens = ref.watch(tokenStoreProvider);
  return _useFakeOtp
      ? FakeAuthRepository(tokens)
      : HttpAuthRepository(ref.watch(apiClientProvider), tokens);
});

final profileRepositoryProvider =
    Provider<ProfileRepository>((ref) => ProfileRepository(ref.watch(apiClientProvider)));
