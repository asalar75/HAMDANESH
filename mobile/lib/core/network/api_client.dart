import 'dart:async';
import 'dart:convert';

import '../auth/token_store.dart';
import 'api_exception.dart';
import 'transport.dart';

typedef Json = Map<String, dynamic>;

/// اعلان پایان قطعی نشست (رد refresh با ۴۰۱/۴۰۳ یا شکست ذخیره/پاک‌سازی امن) به لایهٔ UI.
/// [cleanupFailed]: پاک‌سازی ذخیرهٔ امن تأیید نشده است.
typedef SessionEndedCallback = void Function({required bool cleanupFailed});

abstract class ApiClient {
  Future<Json> get(String path, {CancelToken? cancel});
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel});
  Future<Json> patch(String path, Json body, {CancelToken? cancel});
}

/// کلاینت HTTP.
/// - PERF-03: GETهای هم‌زمان و یکسان یک درخواست مشترک می‌شوند.
/// - PERF-13: timeout؛ retry فقط برای GET (یک بار، خطای شبکه/timeout/5xx)؛ **هرگز برای POST/PATCH**.
/// - PERF-16: لغو واقعی با [CancelToken]/[AbortSignal]؛ در GET مشترک لغو یک مصرف‌کننده بقیه را خراب نمی‌کند.
/// - 401 → refresh تک‌پروازی (single-flight) و یک بار تکرار همان درخواست (درخواست ۴۰۱ اجرا نشده است).
class HttpApiClient implements ApiClient {
  HttpApiClient({
    required this.baseUrl,
    required this.tokens,
    required this.transport,
    required this.acceptLanguage,
    this.timeout = const Duration(seconds: 15),
    this.getRetryDelay = const Duration(milliseconds: 400),
    this.onSessionEnded,
  });

  final Uri baseUrl;
  final TokenStore tokens;
  final Transport transport;
  final String Function() acceptLanguage;
  final Duration timeout;
  final Duration getRetryDelay;
  final SessionEndedCallback? onSessionEnded;

  final Map<String, _Shared> _inflightGets = {};
  Future<bool>? _refreshing;

  @override
  Future<Json> get(String path, {CancelToken? cancel}) {
    // کلید شامل هویت نشست (توکن دسترسی فعلی) + زبان + مسیر/query است؛ با تغییر کاربر/توکن
    // درخواست مشترک قبلی به مصرف‌کنندهٔ جدید داده نمی‌شود. کلید فقط در حافظه و هرگز لاگ نمی‌شود.
    final key = '${tokens.accessToken ?? ''}|${acceptLanguage()}|$path';
    var shared = _inflightGets[key];
    if (shared == null || shared.signal.isAborted) {
      final signal = AbortSignal();
      shared = _Shared(signal);
      final s = shared;
      s.future = _send('GET', path, null, auth: true, retryOnNetwork: true, abort: signal)
          .whenComplete(() {
        if (identical(_inflightGets[key], s)) _inflightGets.remove(key);
      });
      _inflightGets[key] = s;
    }
    return _consume(shared, cancel);
  }

  /// هر مصرف‌کننده جدا لغو می‌شود؛ فقط وقتی همهٔ مصرف‌کننده‌های **فعال** لغو کردند انتقال abort می‌شود.
  /// شمارنده دقیقاً یک بار در success/error/cancel کم می‌شود (مصرف‌کنندهٔ بدون CancelToken هم).
  Future<Json> _consume(_Shared shared, CancelToken? cancel) {
    shared.consumers++;
    final out = Completer<Json>();
    var settled = false;
    void Function()? dispose;
    // true اگر این فراخوانی تسویه را انجام داد
    bool settle() {
      if (settled) return false;
      settled = true;
      shared.consumers--;
      dispose?.call(); // listener از CancelToken حذف می‌شود (یک‌بار)
      return true;
    }

    dispose = cancel?.onCancel(() {
      if (!settle()) return; // پس از settle بی‌اثر
      if (shared.consumers == 0) shared.signal.abort();
      if (!out.isCompleted) out.completeError(const CancelledException());
    });
    shared.future.then((v) {
      if (settle() && !out.isCompleted) out.complete(v);
    }, onError: (Object e, StackTrace st) {
      if (settle() && !out.isCompleted) out.completeError(e, st);
    });
    return out.future;
  }

  @override
  Future<Json> post(String path, Json body, {bool auth = true, CancelToken? cancel}) =>
      _single('POST', path, body, auth, cancel);

  @override
  Future<Json> patch(String path, Json body, {CancelToken? cancel}) =>
      _single('PATCH', path, body, true, cancel);

  /// ⚠️ لغو POST/PATCH در میانهٔ ارسال، اثر سمت سرور را تضمین‌شده نمی‌کند (ممکن است اعمال شده باشد).
  Future<Json> _single(String m, String path, Json body, bool auth, CancelToken? cancel) {
    final signal = AbortSignal();
    final shared = _Shared(signal)
      ..future = _send(m, path, body, auth: auth, retryOnNetwork: false, abort: signal);
    return _consume(shared, cancel);
  }

  Future<Json> _send(String method, String path, Json? body,
      {required bool auth,
      required bool retryOnNetwork,
      bool refreshed = false,
      AbortSignal? abort}) async {
    var attempts = 0;
    while (true) {
      attempts++;
      if (abort?.isAborted ?? false) throw const CancelledException();
      try {
        final headers = <String, String>{
          'Accept': 'application/json',
          'Accept-Language': acceptLanguage(),
          if (auth && tokens.accessToken != null) 'Authorization': 'Bearer ${tokens.accessToken}',
        };
        final resp = await _attempt(RawRequest(
          method,
          baseUrl.resolve(path),
          headers,
          body == null ? null : jsonEncode(body),
        ), abort);

        if (resp.status == 401 && auth && !refreshed && tokens.refreshToken != null) {
          if (await _refresh()) {
            return _send(method, path, body,
                auth: auth, retryOnNetwork: retryOnNetwork, refreshed: true, abort: abort);
          }
        }
        if (resp.status >= 500 && retryOnNetwork && attempts == 1) {
          await Future<void>.delayed(getRetryDelay);
          continue;
        }
        return _decode(resp);
      } on TimeoutException {
        if (abort?.isAborted ?? false) throw const CancelledException();
        if (retryOnNetwork && attempts == 1) {
          await Future<void>.delayed(getRetryDelay);
          continue;
        }
        throw ApiException(status: 0, code: 'network_error', outcomeUnknown: !retryOnNetwork);
      } on ApiException {
        rethrow;
      } on CancelledException {
        rethrow;
      } on SessionCleanupException {
        rethrow; // خطای پاک‌سازی نشست؛ هرگز به network_error تبدیل نمی‌شود
      } catch (_) {
        if (abort?.isAborted ?? false) throw const CancelledException();
        if (retryOnNetwork && attempts == 1) {
          await Future<void>.delayed(getRetryDelay);
          continue;
        }
        throw ApiException(status: 0, code: 'network_error', outcomeUnknown: !retryOnNetwork);
      }
    }
  }

  /// یک تلاش با deadline متصل به AbortSignal: با timeout، درخواست انتقال **واقعاً abort** می‌شود
  /// (قبل از هر retry) و لغو بیرونی ([outer]) نیز به همین سیگنال منتقل می‌شود.
  Future<RawResponse> _attempt(RawRequest base, AbortSignal? outer) {
    final signal = AbortSignal();
    final unlink = outer?.onAbort(signal.abort);
    final req = RawRequest(base.method, base.uri, base.headers, base.body, abort: signal);
    return transport(req).timeout(timeout, onTimeout: () {
      signal.abort();
      throw TimeoutException('deadline');
    }).whenComplete(() => unlink?.call());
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
    final Json data;
    try {
      final resp = await _attempt(
          RawRequest(
            'POST',
            baseUrl.resolve('/api/v1/auth/token/refresh'),
            {'Accept': 'application/json', 'Accept-Language': acceptLanguage()},
            jsonEncode({'refresh_token': rt}),
          ),
          null);
      data = _decode(resp);
    } on ApiException catch (e) {
      // رد قطعی refresh (۴۰۱/۴۰۳) ⇒ نشست پایان یافته. سایر خطاها (مثلاً ۵xx) ⇒ توکن‌ها حفظ می‌شوند.
      // فقط اگر نشست هنوز همان نشستِ شروع‌کنندهٔ refresh است؛ در غیر این صورت (logout + ورود
      // دوباره در زمان پرواز) رد دیررس نباید نشست جدید را پاک کند.
      if ((e.status == 401 || e.status == 403) && tokens.refreshToken == rt) await _endSession();
      return false;
    } catch (_) {
      return false; // خطای شبکه/timeout: توکن‌ها حفظ می‌شوند
    }

    // logout/ورود دیگر در زمان پرواز refresh رخ داده: پاسخ دیررس نباید نشست را زنده کند.
    if (tokens.refreshToken != rt) return false;
    try {
      await tokens.save(
          access: data['access_token'] as String, refresh: data['refresh_token'] as String);
      return true;
    } on SessionSupersededException {
      return false;
    } on TypeError {
      return false; // پاسخ refresh ناقص؛ توکن‌ها دست‌نخورده‌اند
    } catch (e) {
      // ذخیره شکست خورد؛ store نشست را در حافظه پاک کرده است ⇒ پایان نشست قابل مشاهده.
      final cleanupFailed = e is StateError;
      onSessionEnded?.call(cleanupFailed: cleanupFailed);
      if (cleanupFailed) throw const SessionCleanupException();
      return false;
    }
  }

  /// پایان قطعی نشست: پاک‌سازی امن، سپس اعلان به UI. شکست پاک‌سازی با نوع امن منتقل می‌شود.
  Future<void> _endSession() async {
    try {
      await tokens.clear();
    } catch (_) {
      onSessionEnded?.call(cleanupFailed: true);
      throw const SessionCleanupException();
    }
    onSessionEnded?.call(cleanupFailed: false);
  }
}

class _Shared {
  _Shared(this.signal);
  final AbortSignal signal;
  late Future<Json> future;
  int consumers = 0;
}
