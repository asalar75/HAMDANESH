import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/providers.dart';
import '../../../core/network/api_exception.dart';
import '../domain/profile.dart';

/// PERF-16: شمارندهٔ نسل؛ پاسخ کهنه (race) نادیده گرفته می‌شود. PERF-01: AsyncValue ⇒ loading.
class ProfileController extends AsyncNotifier<Profile> {
  int _gen = 0;
  CancelToken? _cancel;

  @override
  Future<Profile> build() {
    ref.onDispose(() => _cancel?.cancel());
    return _load();
  }

  Future<Profile> _load() {
    _cancel?.cancel();
    _cancel = CancelToken();
    return ref.read(profileRepositoryProvider).fetch(cancel: _cancel);
  }

  Future<void> reload() async {
    final my = ++_gen;
    state = const AsyncLoading();
    final next = await AsyncValue.guard(_load);
    if (my == _gen) state = next; // پاسخ قدیمی نادیده
  }

  Future<void> saveDisplayName(String? name) async {
    final my = ++_gen;
    _cancel?.cancel();
    state = const AsyncLoading<Profile>(); // API عمومی؛ بدون optimistic UI
    final next = await AsyncValue.guard(
        () => ref.read(profileRepositoryProvider).updateDisplayName(name));
    if (my == _gen) state = next;
  }
}

/// Riverpod 3 به‌طور پیش‌فرض providerهای ناموفق را تا ۱۰ بار خودکار retry می‌کند؛ برای `/me`
/// ممنوع است: ۴۰۱ باید فوراً به دروازهٔ نشست برسد و خطا باید با «تلاش دوباره» دستی دیده شود.
final profileProvider = AsyncNotifierProvider<ProfileController, Profile>(
  ProfileController.new,
  retry: (retryCount, error) => null,
);
