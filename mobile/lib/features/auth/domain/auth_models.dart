class OtpChallenge {
  const OtpChallenge({required this.challengeId, required this.expiresIn, required this.resendAfter});
  final String challengeId;
  final int expiresIn;
  final int resendAfter;
}

class AuthUser {
  const AuthUser({required this.id, required this.isNew, required this.roles});
  final String id;
  final bool isNew;
  final List<String> roles;
}
