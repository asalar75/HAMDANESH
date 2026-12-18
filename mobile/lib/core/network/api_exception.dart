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

/// لغو سمت فراخواننده (PERF-16)؛ درخواست مشترک GET در حال اجرا ادامه می‌یابد.
class CancelToken {
  bool _cancelled = false;
  bool get isCancelled => _cancelled;
  void cancel() => _cancelled = true;
}
