/// خطای API؛ `code` پایدار و مستقل از زبان است (docs/API.md §خطاها).
class ApiException implements Exception {
  const ApiException(
      {required this.status, required this.code, this.message, this.outcomeUnknown = false});

  /// 0 = خطای شبکه/timeout (پاسخی دریافت نشد).
  final int status;
  final String code;
  final String? message; // fallback سرور؛ مبنای نمایش، ARB + code است

  /// true: درخواست غیرایدمپوتنت (POST/PATCH) timeout/قطع شد و **نتیجهٔ سمت سرور نامعلوم است**؛
  /// هرگز شکست قطعی فرض نشود و بدون Idempotency-Key خودکار تکرار نشود.
  final bool outcomeUnknown;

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

  /// ثبت listener؛ خروجی disposer است (idempotent) و listener را از فهرست حذف می‌کند.
  void Function() onCancel(void Function() f) {
    if (_cancelled) {
      f();
      return () {};
    }
    _listeners.add(f);
    return () => _listeners.remove(f);
  }

  int get listenerCount => _listeners.length;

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
  void Function() onAbort(void Function() f) {
    if (_aborted) {
      f();
      return () {};
    }
    _listeners.add(f);
    return () => _listeners.remove(f);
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
