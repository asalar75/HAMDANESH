import '../../../core/auth/token_store.dart';
import '../../../core/network/api_client.dart';
import '../../../core/network/api_exception.dart';
import '../domain/auth_models.dart';

abstract class AuthRepository {
  Future<OtpChallenge> requestOtp(String phone);
  Future<AuthUser> verifyOtp({required String challengeId, required String code});
  Future<void> signOut();
}

/// نسخهٔ واقعی روی قرارداد موجود `/auth/otp/request|verify` (فقط وقتی سرور در دسترس باشد).
class HttpAuthRepository implements AuthRepository {
  HttpAuthRepository(this._api, this._tokens);
  final ApiClient _api;
  final TokenStore _tokens;

  @override
  Future<OtpChallenge> requestOtp(String phone) async {
    final d = await _api.post('/api/v1/auth/otp/request', {'phone': phone, 'purpose': 'login'},
        auth: false);
    return OtpChallenge(
        challengeId: d['challenge_id'] as String,
        expiresIn: d['expires_in'] as int,
        resendAfter: d['resend_after'] as int);
  }

  @override
  Future<AuthUser> verifyOtp({required String challengeId, required String code}) async {
    final d = await _api.post(
        '/api/v1/auth/otp/verify', {'challenge_id': challengeId, 'code': code}, auth: false);
    await _tokens.save(access: d['access_token'] as String, refresh: d['refresh_token'] as String);
    final u = d['user'] as Map<String, dynamic>;
    return AuthUser(
        id: u['id'] as String,
        isNew: u['is_new'] as bool,
        roles: (u['roles'] as List).cast<String>());
  }

  @override
  Future<void> signOut() => _tokens.clear();
}

/// Adapter ساختگی OTP (OQ-SMS باز است؛ هیچ SMS واقعی). فقط کد `000000` پذیرفته می‌شود.
/// داده‌ها ساختگی‌اند؛ توکن‌های برگشتی نیز ساختگی و بی‌اعتبار برای سرور واقعی‌اند.
class FakeAuthRepository implements AuthRepository {
  FakeAuthRepository(this._tokens);
  final TokenStore _tokens;
  static const validCode = '000000';

  @override
  Future<OtpChallenge> requestOtp(String phone) async {
    if (phone.replaceAll(RegExp(r'\D'), '').length < 10) {
      throw const ApiException(status: 400, code: 'invalid_phone');
    }
    return const OtpChallenge(challengeId: 'fake-challenge', expiresIn: 120, resendAfter: 60);
  }

  @override
  Future<AuthUser> verifyOtp({required String challengeId, required String code}) async {
    if (code != validCode) throw const ApiException(status: 400, code: 'otp_invalid');
    await _tokens.save(access: 'fake-access', refresh: 'fake-refresh');
    return const AuthUser(id: '00000000-0000-4000-8000-000000000000', isNew: true, roles: ['client']);
  }

  @override
  Future<void> signOut() => _tokens.clear();
}
