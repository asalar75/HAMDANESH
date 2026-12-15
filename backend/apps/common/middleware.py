from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

from .request_context import (
    HEADER_NAME,
    reset_client_info,
    reset_request_id,
    resolve_request_id,
    set_client_info,
    set_request_id,
)


class RequestIDMiddleware:
    """Validates/creates X-Request-ID, exposes it on the request and echoes it in the response."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = resolve_request_id(request.headers.get(HEADER_NAME))
        request.request_id = request_id
        token = set_request_id(request_id)
        client = set_client_info(request.META.get("REMOTE_ADDR"), request.headers.get("User-Agent"))
        try:
            response = self.get_response(request)
        finally:
            reset_client_info(client)
            reset_request_id(token)
        response[HEADER_NAME] = request_id
        return response
