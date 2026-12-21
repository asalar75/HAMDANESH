import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../app/providers.dart';
import '../../../app/session.dart';
import '../../../core/error_text.dart';
import '../../../core/locale/locale_controller.dart';
import '../../../l10n/app_localizations.dart';
import '../domain/auth_models.dart';

class LoginPage extends ConsumerStatefulWidget {
  const LoginPage({super.key});
  @override
  ConsumerState<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends ConsumerState<LoginPage> {
  final _phone = TextEditingController();
  final _code = TextEditingController();
  OtpChallenge? _challenge;
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _phone.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _run(Future<void> Function() job) async {
    if (_busy) return; // جلوگیری از ارسال مضاعف (POST بدون retry)
    final l = AppLocalizations.of(context);
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await job();
    } catch (e) {
      if (mounted) setState(() => _error = errorText(l, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = AppLocalizations.of(context);
    final repo = ref.watch(authRepositoryProvider);
    final cleanupFailed = ref.watch(sessionProvider.select((s) => s.cleanupFailed));
    return Scaffold(
      appBar: AppBar(title: Text(l.loginTitle), actions: [
        TextButton(
            onPressed: () => ref.read(localeProvider.notifier).choose('fa'),
            child: Text(l.languageFa)),
        TextButton(
            onPressed: () => ref.read(localeProvider.notifier).choose('en'),
            child: Text(l.languageEn)),
      ]),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          TextField(
              controller: _phone,
              keyboardType: TextInputType.phone,
              textDirection: TextDirection.ltr,
              decoration: InputDecoration(labelText: l.phoneLabel)),
          const SizedBox(height: 12),
          if (_challenge == null)
            FilledButton(
                onPressed: _busy
                    ? null
                    : () => _run(() async {
                          final c = await repo.requestOtp(_phone.text.trim());
                          setState(() => _challenge = c);
                        }),
                child: Text(l.requestOtp))
          else ...[
            TextField(
                controller: _code,
                keyboardType: TextInputType.number,
                textDirection: TextDirection.ltr,
                decoration: InputDecoration(labelText: l.otpLabel)),
            const SizedBox(height: 12),
            FilledButton(
                onPressed: _busy
                    ? null
                    : () => _run(() async {
                          await repo.verifyOtp(
                              challengeId: _challenge!.challengeId, code: _code.text.trim());
                          // دروازهٔ نشست صفحهٔ بعد را تعیین می‌کند.
                          ref.read(sessionProvider.notifier).signedIn();
                        }),
                child: Text(l.verifyOtp)),
          ],
          if (_busy) const Padding(padding: EdgeInsets.only(top: 16), child: LinearProgressIndicator()),
          if (cleanupFailed)
            Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Text(l.errorSessionCleanup,
                    style: TextStyle(color: Theme.of(context).colorScheme.error))),
          if (_error != null)
            Padding(
                padding: const EdgeInsets.only(top: 16),
                child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error))),
        ]),
      ),
    );
  }
}
