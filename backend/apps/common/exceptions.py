"""Shared exceptions (outside the api/services/models layers so every layer may use them)."""

from rest_framework import exceptions, status


class ApiError(exceptions.APIException):
    """Business/transport error with a stable machine-readable ``code``."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "bad_request"
    default_detail = "درخواست نامعتبر است."

    def __init__(
        self,
        code: str | None = None,
        message: str | None = None,
        *,
        status_code: int | None = None,
        details: list[dict[str, str]] | None = None,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(detail=message or self.default_detail, code=code or self.default_code)
        if status_code is not None:
            self.status_code = status_code
        self.error_code = code or self.default_code
        self.details = details or []
        self.headers = headers or {}
