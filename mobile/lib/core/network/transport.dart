import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'api_exception.dart';

class RawRequest {
  const RawRequest(this.method, this.uri, this.headers, this.body, {this.abort});
  final String method;
  final Uri uri;
  final Map<String, String> headers;
  final String? body;
  final AbortSignal? abort; // انتقال باید با این سیگنال درخواست را واقعاً قطع کند
}

class RawResponse {
  const RawResponse(this.status, this.body);
  final int status;
  final String body;
}

typedef Transport = Future<RawResponse> Function(RawRequest request);

/// انتقال پیش‌فرض بدون وابستگی خارجی (dart:io) — تا تعیین تکلیف P-31 (کتابخانهٔ HTTP).
Transport ioTransport({Duration connectTimeout = const Duration(seconds: 10)}) {
  final client = HttpClient()..connectionTimeout = connectTimeout;
  return (req) async {
    final r = await client.openUrl(req.method, req.uri);
    req.abort?.onAbort(() => r.abort(const CancelledException()));
    req.headers.forEach(r.headers.set);
    if (req.body != null) {
      r.headers.contentType = ContentType.json;
      r.add(utf8.encode(req.body!));
    }
    final resp = await r.close();
    final text = await resp.transform(utf8.decoder).join();
    return RawResponse(resp.statusCode, text);
  };
}
