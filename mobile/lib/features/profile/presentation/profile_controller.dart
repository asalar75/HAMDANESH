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
    final prev = state;
    state = const AsyncLoading<Profile>().copyWithPrevious(prev); // بدون optimistic UI
    final next = await AsyncValue.guard(
        () => ref.read(profileRepositoryProvider).updateDisplayName(name));
    if (my == _gen) state = next;
  }
}

final profileProvider = AsyncNotifierProvider<ProfileController, Profile>(ProfileController.new);
