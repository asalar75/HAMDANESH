"""Idempotency service (docs/API.md Idempotency-Key, docs/DATABASE.md common_idempotency_keys).

Semantics
* same (user, method, path, key) + same request hash + completed -> replay stored response;
* same scope/key + different request hash                       -> 422 idempotency_key_reuse;
* same scope/key while a first request is running               -> 409 conflict (+ Retry-After);
* a running request that crashed is recoverable once its lease expires;
* handler exceptions release the key (nothing stored) so the client may retry;
* the handler runs inside ONE transaction together with the completion update, so the business
  effect and the stored response commit atomically.
"""

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.common.exceptions import ApiError
from apps.common.models import IdempotencyKey

MAX_KEY_LENGTH = 128


@dataclass(frozen=True)
class IdempotentResult:
    status: int
    body: Any
    replayed: bool


def validate_key(raw: str | None, *, required: bool = True) -> str | None:
    """Header must be a UUIDv4 string (docs/API.md)."""
    if not raw:
        if required:
            raise ApiError(
                "idempotency_key_required", "هدر Idempotency-Key الزامی است.", status_code=400
            )
        return None
    try:
        parsed = uuid.UUID(raw)
    except ValueError:
        parsed = None
    if (
        parsed is None
        or parsed.version != 4
        or str(parsed) != raw.lower()
        or len(raw) > MAX_KEY_LENGTH
    ):
        raise ApiError(
            "validation_error",
            "Idempotency-Key باید یک UUIDv4 معتبر باشد.",
            status_code=400,
            details=[
                {"field": "Idempotency-Key", "code": "invalid", "message": "UUIDv4 معتبر نیست."}
            ],
        )
    return str(parsed)


def request_fingerprint(method: str, path: str, body: bytes) -> str:
    """SHA-256 over method, path and the canonical JSON body (raw bytes if not JSON)."""
    try:
        canonical = json.dumps(
            json.loads(body or b"null"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    except (ValueError, UnicodeDecodeError):
        canonical = body
    digest = hashlib.sha256()
    for part in (method.upper().encode(), b"\0", path.encode(), b"\0", canonical):
        digest.update(part)
    return digest.hexdigest()


def _conflict(retry_after: int) -> ApiError:
    return ApiError(
        "conflict",
        "درخواست قبلی با همین کلید هنوز در حال پردازش است.",
        status_code=409,
        headers={"Retry-After": str(max(retry_after, 1))},
    )


def _reuse_error() -> ApiError:
    return ApiError(
        "idempotency_key_reuse",
        "این کلید قبلاً با درخواست دیگری استفاده شده است.",
        status_code=422,
    )


def execute(
    *,
    key: str,
    user_id: uuid.UUID | None,
    method: str,
    path: str,
    request_hash: str,
    handler: Callable[[], tuple[int, Any]],
    resource_type: str = "",
) -> IdempotentResult:
    """Run ``handler`` at most once for (user, method, path, key). Returns (status, JSON body)."""
    lease = timedelta(seconds=settings.IDEMPOTENCY_LEASE_SECONDS)
    now = timezone.now()
    scope = {"user_id": user_id, "method": method, "path": path, "key": key}

    try:
        with transaction.atomic():
            record = IdempotencyKey.objects.create(
                **scope,
                request_hash=request_hash,
                status=IdempotencyKey.Status.IN_PROGRESS,
                expires_at=now + lease,
            )
    except IntegrityError:
        existing = IdempotencyKey.objects.filter(**scope).first()
        if existing is None:  # deleted between the two statements: ask the client to retry
            raise _conflict(1) from None
        if existing.request_hash != request_hash:
            raise _reuse_error() from None
        if existing.status == IdempotencyKey.Status.COMPLETED:
            return IdempotentResult(existing.response_status or 200, existing.response_body, True)
        # in_progress: take over only if the previous run's lease has expired (crash recovery)
        taken = IdempotencyKey.objects.filter(
            pk=existing.pk,
            status=IdempotencyKey.Status.IN_PROGRESS,
            expires_at__lte=now,
        ).update(expires_at=now + lease)
        if taken != 1:
            remaining = int((existing.expires_at - now).total_seconds())
            raise _conflict(remaining) from None
        record = existing

    try:
        with transaction.atomic():
            status, body = handler()
            IdempotencyKey.objects.filter(pk=record.pk).update(
                status=IdempotencyKey.Status.COMPLETED,
                response_status=status,
                response_body=body,
                resource_type=resource_type,
                expires_at=timezone.now() + timedelta(seconds=settings.IDEMPOTENCY_TTL_SECONDS),
            )
    except BaseException:
        # Nothing was committed by the handler's transaction; free the key so the client can retry.
        IdempotencyKey.objects.filter(
            pk=record.pk, status=IdempotencyKey.Status.IN_PROGRESS
        ).delete()
        raise
    return IdempotentResult(status, body, False)


def purge_expired(now=None) -> int:
    """Delete completed keys past retention (in_progress rows are handled by lease takeover)."""
    now = now or timezone.now()
    deleted, _ = IdempotencyKey.objects.filter(
        status=IdempotencyKey.Status.COMPLETED, expires_at__lt=now
    ).delete()
    return deleted
