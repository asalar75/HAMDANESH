"""Error envelope (docs/API.md §4): {"error": {code, message, details, request_id}}."""

from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404, HttpRequest, JsonResponse
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from apps.common.exceptions import ApiError
from apps.common.request_context import get_request_id


def error_body(code: str, message: str, details: list[dict[str, str]] | None = None) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or [],
            "request_id": get_request_id(),
        }
    }


def _flatten_validation(detail: Any, prefix: str = "") -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    if isinstance(detail, dict):
        for key, value in detail.items():
            field = f"{prefix}.{key}" if prefix else str(key)
            out.extend(_flatten_validation(value, field))
    elif isinstance(detail, list):
        for item in detail:
            if isinstance(item, dict | list):
                out.extend(_flatten_validation(item, prefix))
            else:
                out.append(
                    {
                        "field": prefix,
                        "code": getattr(item, "code", "invalid"),
                        "message": str(item),
                    }
                )
    else:
        out.append(
            {"field": prefix, "code": getattr(detail, "code", "invalid"), "message": str(detail)}
        )
    return out


_CODES = {
    exceptions.NotAuthenticated: ("unauthenticated", "احراز هویت لازم است."),
    exceptions.AuthenticationFailed: ("unauthenticated", "احراز هویت نامعتبر است."),
    exceptions.PermissionDenied: ("permission_denied", "دسترسی مجاز نیست."),
    exceptions.NotFound: ("not_found", "یافت نشد."),
    exceptions.MethodNotAllowed: ("method_not_allowed", "روش درخواست مجاز نیست."),
    exceptions.NotAcceptable: ("not_acceptable", "قالب پاسخ درخواستی پشتیبانی نمی‌شود."),
    exceptions.UnsupportedMediaType: ("unsupported_media_type", "نوع محتوا پشتیبانی نمی‌شود."),
    exceptions.ParseError: ("bad_request", "بدنهٔ درخواست قابل‌خواندن نیست."),
    exceptions.Throttled: ("rate_limited", "تعداد درخواست‌ها بیش از حد مجاز است."),
}


def exception_handler(exc: Exception, context: dict) -> Response | None:
    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # unexpected errors -> Django 500 -> handler500 (JSON envelope)

    # DRF converts these two internally; classify them the same way here.
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    if isinstance(exc, ApiError):
        body = error_body(exc.error_code, str(exc.detail), exc.details)
    elif isinstance(exc, exceptions.ValidationError):
        body = error_body("validation_error", "ورودی نامعتبر است.", _flatten_validation(exc.detail))
    else:
        code, message = "bad_request", str(getattr(exc, "detail", "درخواست نامعتبر است."))
        for klass, (known_code, known_message) in _CODES.items():
            if isinstance(exc, klass):
                code, message = known_code, known_message
                break
        body = error_body(code, message)
    response.data = body
    if isinstance(exc, ApiError):
        for header, value in exc.headers.items():
            response[header] = value
    return response


def handler404(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    body = error_body("not_found", "یافت نشد.")
    return JsonResponse(body, status=404, json_dumps_params={"ensure_ascii": False})


def handler500(request: HttpRequest) -> JsonResponse:
    body = error_body("internal_error", "خطای داخلی سرور.")
    return JsonResponse(body, status=500, json_dumps_params={"ensure_ascii": False})


__all__ = ["ApiError", "error_body", "exception_handler", "handler404", "handler500"]
