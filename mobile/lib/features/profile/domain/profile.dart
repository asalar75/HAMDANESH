class Profile {
  const Profile({required this.id, required this.displayName, required this.locale, required this.timezone});
  final String id;
  final String? displayName;
  final String locale;
  final String timezone;

  factory Profile.fromJson(Map<String, dynamic> j) => Profile(
        id: j['id'] as String,
        displayName: j['display_name'] as String?,
        locale: j['locale'] as String,
        timezone: j['timezone'] as String,
      );
}
