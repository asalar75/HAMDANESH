import '../l10n/app_localizations.dart';
import 'auth/token_store.dart';
import 'network/api_exception.dart';

/// پیام کاربر از `error.code` + ARB؛ `message` سرور فقط fallback آخر (P-16).
String errorText(AppLocalizations l, Object error) {
  if (error is ApiException) {
    switch (error.code) {
      case 'otp_invalid':
        return l.errorOtpInvalid;
      case 'otp_expired':
        return l.errorOtpExpired;
      case 'rate_limited':
      case 'otp_attempts_exceeded':
        return l.errorRateLimited;
      case 'account_restricted':
        return l.errorAccountRestricted;
      case 'unauthenticated':
      case 'invalid_refresh_token':
        return l.errorUnauthenticated;
      case 'network_error':
        return l.errorNetwork;
      default:
        return error.message ?? l.errorGeneric;
    }
  }
  if (error is SessionCleanupException) return l.errorSessionCleanup;
  return l.errorGeneric;
}
