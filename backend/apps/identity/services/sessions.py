"""Sessions, refresh rotation, revocation and access-token authentication (M2.3; P-06).

Security model
* Refresh rotation runs in ONE transaction that row-locks the session. Each refresh consumes the
  presented token (its hash moves to ``identity_refresh_token_history``) and installs a new one.
* A presented token that is not the session's current one but is in the history is a REPLAY: the
  session is revoked (``refresh_reuse``) and a security event is logged. This holds for tokens of
  any past generation, and for two concurrent refreshes with the same token: the first wins, the
  second is a replay and revokes the session, so no two live tokens can ever remain. (A legitimate
  client that double-submits therefore gets signed out; that is the intended strict behaviour.)
* Access tokens are JWTs, but EVERY authenticated request also checks the session row (revoked /
  expired / user status). Revocation is therefore immediate, at the cost of one indexed lookup
  per request (the access token is not "stateless" in this design).
* No raw token is stored or logged. The audit_* tables belong to M2.5, so security events are
  structured log lines for now (``security_event kind=...``).
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.common.contracts import audit as audit_port
from apps.identity.models import RefreshTokenHistory, Session, User

from . import tokens

logger = logging.getLogger(__name__)
# Owner decision on PR #6 (2026-12-13): deactivated is treated exactly like suspended/banned.
RESTRICTED = (User.Status.SUSPENDED, User.Status.BANNED, User.Status.DEACTIVATED)


class InvalidRefreshToken(Exception):
    """Unknown / expired / revoked / replayed refresh token (one indistinguishable error)."""


class AccountRestricted(Exception):
    pass


class InvalidSession(Exception):
    """Access token is well-formed but its session is revoked/expired/unknown."""


@dataclass(frozen=True)
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int
    session_id: uuid.UUID


def _security_event(kind: str, *, session_id, user_id) -> None:
    logger.warning("security_event kind=%s session=%s user=%s", kind, session_id, user_id)
    if kind == "refresh_reuse_detected":  # durable record via the audit port (best-effort)
        audit_port.emit_security_event(
            audit_port.SecurityEventData(
                kind=kind,
                severity="critical",
                user_id=user_id,
                details={"session_id": str(session_id), "action": "session_revoked"},
            )
        )


def _issue(user: User, session: Session, refresh: str) -> TokenPair:
    access, ttl = tokens.issue_access_token(
        user_id=user.id, session_id=session.id, not_after=session.expires_at
    )
    return TokenPair(access, refresh, ttl, session.id)


def create_session(*, user: User, ip: str | None, user_agent: str | None) -> TokenPair:
    now = timezone.now()
    refresh = tokens.new_refresh_token()
    session = Session.objects.create(
        user=user,
        refresh_token_hash=tokens.hash_refresh_token(refresh),
        ip=ip,
        user_agent=(user_agent or "")[:255] or None,
        last_used_at=now,
        expires_at=now + timedelta(seconds=settings.REFRESH_TOKEN_TTL_SECONDS),
    )
    return _issue(user, session, refresh)


def rotate_refresh_token(*, refresh_token: str) -> TokenPair:
    presented = tokens.hash_refresh_token(refresh_token)
    # Unlocked lookup only to find WHICH session to lock; every decision is re-made under the lock.
    session_id = (
        Session.objects.filter(refresh_token_hash=presented).values_list("id", flat=True).first()
    )
    if session_id is None:
        session_id = (
            RefreshTokenHistory.objects.filter(token_hash=presented)
            .values_list("session_id", flat=True)
            .first()
        )
    if session_id is None:
        raise InvalidRefreshToken

    now = timezone.now()
    outcome = "invalid"
    pair: TokenPair | None = None
    reuse_user_id = None
    with transaction.atomic():
        session = Session.objects.select_for_update().select_related("user").get(id=session_id)
        user = session.user
        if session.revoked_at is not None or session.expires_at <= now:
            outcome = "invalid"
        elif session.refresh_token_hash != presented:
            # Consumed token presented again (replay): revoke the whole session.
            session.revoked_at = now
            session.revoke_reason = "refresh_reuse"
            session.save(update_fields=["revoked_at", "revoke_reason"])
            reuse_user_id = user.id
            outcome = "reuse"
        elif user.status in RESTRICTED:
            session.revoked_at = now
            session.revoke_reason = "account_restricted"
            session.save(update_fields=["revoked_at", "revoke_reason"])
            outcome = "restricted"
        else:
            new_refresh = tokens.new_refresh_token()
            RefreshTokenHistory.objects.create(session=session, token_hash=presented)
            session.previous_refresh_hash = presented
            session.refresh_token_hash = tokens.hash_refresh_token(new_refresh)
            session.last_used_at = now
            session.save(
                update_fields=["previous_refresh_hash", "refresh_token_hash", "last_used_at"]
            )
            pair = _issue(user, session, new_refresh)
            outcome = "ok"
    if outcome == "ok" and pair is not None:
        return pair
    if outcome == "reuse":
        _security_event("refresh_reuse_detected", session_id=session_id, user_id=reuse_user_id)
        raise InvalidRefreshToken
    if outcome == "restricted":
        raise AccountRestricted
    raise InvalidRefreshToken


@dataclass(frozen=True)
class Authenticated:
    user: User
    session_id: uuid.UUID
    jti: uuid.UUID


def authenticate_access_token(token: str) -> Authenticated:
    """Verify the JWT, then the live session and user. Reusable for a future WebSocket ticket."""
    claims = tokens.decode_access_token(token)  # raises tokens.InvalidAccessToken
    now = timezone.now()
    session = (
        Session.objects.select_related("user")
        .filter(id=claims.session_id, user_id=claims.user_id)
        .first()
    )
    if session is None or session.revoked_at is not None or session.expires_at <= now:
        raise InvalidSession
    if session.user.status in RESTRICTED:
        # Revoke the session as well (idempotent; only if still live), then refuse.
        Session.objects.filter(id=session.id, revoked_at__isnull=True).update(
            revoked_at=now, revoke_reason="account_restricted"
        )
        raise AccountRestricted
    return Authenticated(session.user, session.id, claims.jti)


def revoke_session(*, user: User, session_id: uuid.UUID, reason: str = "logout") -> bool:
    """Revoke one of the USER's own sessions. False if it is not theirs / unknown / already gone."""
    updated = Session.objects.filter(
        id=session_id, user_id=user.id, revoked_at__isnull=True
    ).update(revoked_at=timezone.now(), revoke_reason=reason)
    return updated == 1


def list_active_sessions(*, user: User) -> list[Session]:
    return list(
        Session.objects.filter(
            user_id=user.id, revoked_at__isnull=True, expires_at__gt=timezone.now()
        ).order_by("-last_used_at")
    )
