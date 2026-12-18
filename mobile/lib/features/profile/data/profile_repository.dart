import '../../../core/network/api_client.dart';
import '../../../core/network/api_exception.dart';
import '../domain/profile.dart';

class ProfileRepository {
  ProfileRepository(this._api);
  final ApiClient _api;

  Future<Profile> fetch({CancelToken? cancel}) async =>
      Profile.fromJson(await _api.get('/api/v1/me', cancel: cancel));

  /// PATCH غیرایدمپوتنت‌نبودن: retry خودکار ندارد. بدون optimistic UI.
  Future<Profile> updateDisplayName(String? name, {CancelToken? cancel}) async =>
      Profile.fromJson(await _api.patch('/api/v1/me', {'display_name': name}, cancel: cancel));
}
