"""View decorator wiring the idempotency service into DRF views."""

import functools
import json
from collections.abc import Callable

from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from apps.common.fingerprint import request_fingerprint
from apps.common.services import idempotency

HEADER = "Idempotency-Key"


def idempotent(*, required: bool = True, resource_type: str = "") -> Callable:
    """Decorate a DRF view method (post/put/patch/delete). Replayed responses carry
    ``Idempotent-Replayed: true``. Handler results must be JSON-serialisable."""

    def decorator(view_method: Callable) -> Callable:
        @functools.wraps(view_method)
        def wrapper(self, request, *args, **kwargs):
            key = idempotency.validate_key(request.headers.get(HEADER), required=required)
            if key is None:
                return view_method(self, request, *args, **kwargs)

            user = getattr(request, "user", None)
            user_id = (
                getattr(user, "pk", None) if getattr(user, "is_authenticated", False) else None
            )

            def handler() -> tuple[int, object]:
                response = view_method(self, request, *args, **kwargs)
                if not isinstance(response, Response):
                    raise TypeError("idempotent views must return a DRF Response")
                body = json.loads(JSONRenderer().render(response.data) or b"null")
                return response.status_code, body

            result = idempotency.execute(
                key=key,
                user_id=user_id,
                method=request.method,
                path=request.path,
                request_hash=request_fingerprint(
                    request.method,
                    request.path,
                    request.body,
                    request.META.get("QUERY_STRING", ""),
                ),
                handler=handler,
                resource_type=resource_type,
            )
            response = Response(result.body, status=result.status)
            response[HEADER] = key
            if result.replayed:
                response["Idempotent-Replayed"] = "true"
            return response

        return wrapper

    return decorator
