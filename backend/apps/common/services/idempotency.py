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

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.common.exceptions import ApiError
from apps.common.fingerprint import normalize_key
from apps.common.models import IdempotencyKey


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
    key = normalize_key(raw)
    if key is None:
        raise ApiError(
            "validation_error",
            "Idempotency-Key باید یک UUIDv4 معتبر باشد.",
            status_code=400,
            details=[
                {"field": "Idempotency-Key", "code": "invalid", "message": "UUIDv4 معتبر نیست."}
            ],
        )
    return key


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


class LeaseLost(ApiError):
    """The lease on an in-progress key was taken over by another request while this one ran."""

    def __init__(self) -> None:
        super().__init__(
            "conflict",
            "پردازش این درخواست توسط تلاش دیگری جایگزین شد؛ دوباره تلاش کنید.",
            status_code=409,
            headers={"Retry-After": "1"},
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
    """Run ``handler`` at most once for (user, method, path, key). Returns (status, JSON body).

    Ownership: the lease deadline stored in ``expires_at`` identifies the current owner. Every
    later write (completion, release) is conditional on that exact deadline, so a slow request
    whose lease was taken over can neither overwrite nor delete the new owner's row; its own
    transaction (business effects included) is rolled back via ``LeaseLost``.
    """
    lease = timedelta(seconds=settings.IDEMPOTENCY_LEASE_SECONDS)
    now = timezone.now()
    deadline = now + lease
    scope = {"user_id": user_id, "method": method, "path": path, "key": key}

    try:
        with transaction.atomic():
            record = IdempotencyKey.objects.create(
                **scope,
                request_hash=request_hash,
                status=IdempotencyKey.Status.IN_PROGRESS,
                expires_at=deadline,
            )
    except IntegrityError:
        existing = IdempotencyKey.objects.filter(**scope).first()
        if existing is None:  # deleted between the two statements: ask the client to retry
            raise _conflict(1) from None
        if existing.status == IdempotencyKey.Status.COMPLETED and existing.expires_at <= now:
            # Retention elapsed: the key is reusable. Remove the stale row and start over.
            IdempotencyKey.objects.filter(
                pk=existing.pk,
                status=IdempotencyKey.Status.COMPLETED,
                expires_at=existing.expires_at,
            ).delete()
            return execute(
                key=key,
                user_id=user_id,
                method=method,
                path=path,
                request_hash=request_hash,
                handler=handler,
                resource_type=resource_type,
            )
        if existing.request_hash != request_hash:
            raise _reuse_error() from None
        if existing.status == IdempotencyKey.Status.COMPLETED:
            return IdempotentResult(existing.response_status or 200, existing.response_body, True)
        # in_progress: take over only if the previous run's lease has expired (crash recovery)
        taken = IdempotencyKey.objects.filter(
            pk=existing.pk,
            status=IdempotencyKey.Status.IN_PROGRESS,
            expires_at=existing.expires_at,
            expires_at__lte=now,
        ).update(expires_at=deadline)
        if taken != 1:
            remaining = int((existing.expires_at - now).total_seconds())
            raise _conflict(remaining) from None
        record = existing

    owned = IdempotencyKey.objects.filter(
        pk=record.pk, status=IdempotencyKey.Status.IN_PROGRESS, expires_at=deadline
    )
    try:
        with transaction.atomic():
            status, body = handler()
            completed = owned.update(
                status=IdempotencyKey.Status.COMPLETED,
                response_status=status,
                response_body=body,
                resource_type=resource_type,
                expires_at=timezone.now() + timedelta(seconds=settings.IDEMPOTENCY_TTL_SECONDS),
            )
            if completed != 1:
                raise LeaseLost  # rolls back the handler's effects too
    except BaseException:
        # The handler's transaction rolled back; free the key (only if still ours) for a retry.
        owned.delete()
        raise
    return IdempotentResult(status, body, False)


def purge_expired(now=None) -> int:
    """Delete completed keys past retention (in_progress rows are handled by lease takeover)."""
    now = now or timezone.now()
    deleted, _ = IdempotencyKey.objects.filter(
        status=IdempotencyKey.Status.COMPLETED, expires_at__lt=now
    ).delete()
    return deleted
