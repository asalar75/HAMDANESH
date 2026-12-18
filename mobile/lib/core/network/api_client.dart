import 'dart:async';
import 'dart:convert';

import '../auth/token_store.dart';
import 'api_exception.dart';
import 'transport.dart';

typedef Json = Map<String, dynamic>;

abstract class ApiClient {
  Future<Json> get(String path, {CancelToken? cancel});
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel});
  Future<Json> patch(String path, Json body, {CancelToken? cancel});
}

/// کلاینت HTTP.
/// - PERF-03: GETهای هم‌زمان و یکسان یک درخواست مشترک می‌شوند.
/// - PERF-13: timeout؛ retry فقط برای GET (یک بار، خطای شبکه/timeout/5xx)؛ **هرگز برای POST/PATCH**.
/// - PERF-16: لغو سمت فراخواننده با [CancelToken].
/// - 401 → refresh تک‌پروازی (single-flight) و یک بار تکرار همان درخواست (درخواست ۴۰۱ اجرا نشده است).
class HttpApiClient implements ApiClient {
  HttpApiClient({
    required this.baseUrl,
    required this.tokens,
    required this.transport,
    required this.acceptLanguage,
    this.timeout = const Duration(seconds: 15),
    this.getRetryDelay = const Duration(milliseconds: 400),
  });

  final Uri baseUrl;
  final TokenStore tokens;
  final Transport transport;
  final String Function() acceptLanguage;
  final Duration timeout;
  final Duration getRetryDelay;

  final Map<String, Future<Json>> _inflightGets = {};
  Future<bool>? _refreshing;

  @override
  Future<Json> get(String path, {CancelToken? cancel}) async {
    final key = '${acceptLanguage()}|$path'; // کلید شامل توکن نیست؛ نشست یکتاست
    final shared = _inflightGets.putIfAbsent(
      key,
      () => _send('GET', path, null, auth: true, retryOnNetwork: true)
          .whenComplete(() => _inflightGets.remove(key)),
    );
    return _withCancel(shared, cancel);
  }

  @override
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel}) =>
      _withCancel(_send('POST', path, body, auth: auth, retryOnNetwork: false), cancel);

  @override
  Future<Json> patch(String path, Json body, {CancelToken? cancel}) =>
      _withCancel(_send('PATCH', path, body, auth: true, retryOnNetwork: false), cancel);

  Future<Json> _withCancel(Future<Json> f, CancelToken? cancel) async {
    final result = await f;
    if (cancel?.isCancelled ?? false) throw const CancelledException();
    return result;
  }

  Future<Json> _send(String method, String path, Json? body,
      {required bool auth, required bool retryOnNetwork, bool refreshed = false}) async {
    var attempts = 0;
    while (true) {
      attempts++;
      try {
        final headers = <String, String>{
          'Accept': 'application/json',
          'Accept-Language': acceptLanguage(),
          if (auth && tokens.accessToken != null) 'Authorization': 'Bearer ${tokens.accessToken}',
        };
        final resp = await transport(RawRequest(
          method,
          baseUrl.resolve(path),
          headers,
          body == null ? null : jsonEncode(body),
        )).timeout(timeout);

        if (resp.status == 401 && auth && !refreshed && tokens.refreshToken != null) {
          if (await _refresh()) {
            return _send(method, path, body,
                auth: auth, retryOnNetwork: retryOnNetwork, refreshed: true);
          }
        }
        if (resp.status >= 500 && retryOnNetwork && attempts == 1) {
          await Future<void>.delayed(getRetryDelay);
          continue;
        }
        return _decode(resp);
      } on TimeoutException {
        if (retryOnNetwork && attempts == 1) {
          await Future<void>.delayed(getRetryDelay);
          continue;
        }
        throw const ApiException(status: 0, code: 'network_error');
      } on ApiException {
        rethrow;
      } catch (_) {
        if (retryOnNetwork && attempts == 1) {
          await Future<void>.delayed(getRetryDelay);
          continue;
        }
        throw const ApiException(status: 0, code: 'network_error');
      }
    }
  }

  Json _decode(RawResponse r) {
    Object? parsed;
    try {
      parsed = r.body.isEmpty ? null : jsonDecode(r.body);
    } catch (_) {
      parsed = null;
    }
    if (r.status >= 200 && r.status < 300) {
      if (parsed is Json) return (parsed['data'] as Json?) ?? <String, dynamic>{};
      return <String, dynamic>{};
    }
    final err = (parsed is Json ? parsed['error'] : null);
    throw ApiException(
      status: r.status,
      code: err is Json ? (err['code'] as String? ?? 'unknown') : 'unknown',
      message: err is Json ? err['message'] as String? : null,
    );
  }

  Future<bool> _refresh() => _refreshing ??= _doRefresh().whenComplete(() => _refreshing = null);

  Future<bool> _doRefresh() async {
    final rt = tokens.refreshToken;
    if (rt == null) return false;
    try {
      final resp = await transport(RawRequest(
        'POST',
        baseUrl.resolve('/api/v1/auth/token/refresh'),
        {'Accept': 'application/json', 'Accept-Language': acceptLanguage()},
        jsonEncode({'refresh_token': rt}),
      )).timeout(timeout);
      final data = _decode(resp);
      await tokens.save(
          access: data['access_token'] as String, refresh: data['refresh_token'] as String);
      return true;
    } on ApiException catch (e) {
      // رد قطعی refresh (۴۰۱/۴۰۳) ⇒ نشست پایان یافته. خطای شبکه ⇒ توکن‌ها حفظ می‌شوند.
      if (e.status == 401 || e.status == 403) await tokens.clear();
      return false;
    } catch (_) {
      return false;
    }
  }
}
