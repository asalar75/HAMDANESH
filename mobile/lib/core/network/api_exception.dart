/// خطای API؛ `code` پایدار و مستقل از زبان است (docs/API.md §خطاها).
class ApiException implements Exception {
  const ApiException({required this.status, required this.code, this.message});

  /// 0 = خطای شبکه/timeout (پاسخی دریافت نشد).
  final int status;
  final String code;
  final String? message; // fallback سرور؛ مبنای نمایش، ARB + code است

  bool get isNetwork => status == 0;

  @override
  String toString() => 'ApiException($status, $code)'; // بدون message/توکن
}

class CancelledException implements Exception {
  const CancelledException();
}

/// سیگنال لغو سمت فراخواننده (PERF-16). با [cancel] مصرف‌کننده بلافاصله [CancelledException]
/// می‌گیرد و (اگر آخرین مصرف‌کنندهٔ درخواست مشترک باشد) انتقال واقعاً abort می‌شود.
class CancelToken {
  bool _cancelled = false;
  final List<void Function()> _listeners = [];
  bool get isCancelled => _cancelled;

  void onCancel(void Function() f) {
    if (_cancelled) {
      f();
    } else {
      _listeners.add(f);
    }
  }

  void cancel() {
    if (_cancelled) return;
    _cancelled = true;
    for (final f in List.of(_listeners)) {
      f();
    }
    _listeners.clear();
  }
}

/// سیگنال abort برای لایهٔ انتقال.
class AbortSignal {
  bool _aborted = false;
  final List<void Function()> _listeners = [];
  bool get isAborted => _aborted;
  void onAbort(void Function() f) {
    if (_aborted) {
      f();
    } else {
      _listeners.add(f);
    }
  }

  void abort() {
    if (_aborted) return;
    _aborted = true;
    for (final f in List.of(_listeners)) {
      f();
    }
    _listeners.clear();
  }
}
