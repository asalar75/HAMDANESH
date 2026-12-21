import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/session.dart';
import '../../../core/error_text.dart';
import '../../../l10n/app_localizations.dart';
import 'profile_controller.dart';

class ProfilePage extends ConsumerWidget {
  const ProfilePage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l = AppLocalizations.of(context);
    // PERF-23: فقط وضعیت لازم را می‌خوانیم؛ تغییر بی‌ربط rebuild نمی‌سازد.
    final isLoading = ref.watch(profileProvider.select((s) => s.isLoading));
    final hasError = ref.watch(profileProvider.select((s) => s.hasError));
    final name = ref.watch(profileProvider.select((s) => s.value?.displayName));
    final hasValue = ref.watch(profileProvider.select((s) => s.hasValue));

    return Scaffold(
      appBar: AppBar(title: Text(l.profileTitle), actions: [
        TextButton(
            // await داخل کنترلر؛ خطای پاک‌سازی در state نشست دیده می‌شود (نه unhandled).
            onPressed: () => ref.read(sessionProvider.notifier).signOut(),
            child: Text(l.logout)),
      ]),
      body: ListView.builder( // PERF-21: lazy
        padding: const EdgeInsets.all(16),
        itemCount: 2,
        itemBuilder: (context, i) {
          if (i == 0) {
            if (isLoading && !hasValue) return _Skeleton(label: l.loading); // PERF-01
            if (hasError && !hasValue) {
              final err = ref.read(profileProvider).error!;
              return Column(children: [
                Text(errorText(l, err)),
                TextButton(
                    onPressed: () => ref.read(profileProvider.notifier).reload(),
                    child: Text(l.retry)),
              ]);
            }
            return ListTile(title: Text(l.displayNameLabel), subtitle: Text(name ?? '—'));
          }
          return const SizedBox.shrink();
        },
      ),
    );
  }
}

class _Skeleton extends StatelessWidget {
  const _Skeleton({required this.label});
  final String label;
  @override
  Widget build(BuildContext context) => Semantics(
        label: label,
        child: Container(
            height: 56,
            decoration: BoxDecoration(
                color: Theme.of(context).colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(8))),
      );
}
