import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../features/auth/presentation/login_page.dart';
import '../features/profile/presentation/profile_page.dart';
import '../l10n/app_localizations.dart';
import 'session.dart';

/// صفحهٔ آغازین بر پایهٔ وضعیت نشست: checking ⇒ انتظار، signedIn ⇒ پروفایل، signedOut ⇒ ورود.
class SessionGate extends ConsumerWidget {
  const SessionGate({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final status = ref.watch(sessionProvider.select((s) => s.status));
    switch (status) {
      case SessionStatus.checking:
        final l = AppLocalizations.of(context);
        return Scaffold(
          body: Center(
            child: Semantics(label: l.loading, child: const CircularProgressIndicator()),
          ),
        );
      case SessionStatus.signedIn:
        return const ProfilePage();
      case SessionStatus.signedOut:
        return const LoginPage();
    }
  }
}
