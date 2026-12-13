"""Access JWT (HS256) and opaque refresh tokens (P-06).

* The algorithm is the single allowlisted value from settings; the header ``alg`` is never
  trusted (``alg=none`` and anything else is rejected). Keys come from settings, selected by the
  ``kid`` header; unknown ``kid`` is rejected. The signing key is dedicated (not SECRET_KEY).
* Claims are minimal: sub, sid, iat, exp, iss, aud, jti; all are required and type-checked.
* Refresh tokens are 48 random bytes (CSPRNG, urlsafe); only their SHA-256 is ever stored.
"""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

import jwt
from django.conf import settings
from django.utils import timezone

REQUIRED_CLAIMS = ["sub", "sid", "iat", "exp", "iss", "aud", "jti"]


class InvalidAccessToken(Exception):
    """Any structural/signature/claim problem; the reason is deliberately not exposed."""


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID
    jti: uuid.UUID


def _keys() -> dict[str, str]:
    return {settings.JWT_KEY_ID: settings.JWT_SIGNING_KEY, **settings.JWT_PREVIOUS_KEYS}


def issue_access_token(
    *, user_id: uuid.UUID, session_id: uuid.UUID, not_after: datetime | None = None
) -> tuple[str, int]:
    """``not_after`` (the session's absolute expiry) caps the token so it never outlives it."""
    now = timezone.now()
    exp = now + timedelta(seconds=settings.ACCESS_TOKEN_TTL_SECONDS)
    if not_after is not None and not_after < exp:
        exp = not_after
    payload = {
        "sub": str(user_id),
        "sid": str(session_id),
        "iat": now,
        "exp": exp,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "jti": str(uuid.uuid4()),
    }
    token = jwt.encode(
        payload,
        settings.JWT_SIGNING_KEY,
        algorithm=settings.JWT_ALGORITHM,
        headers={"kid": settings.JWT_KEY_ID},
    )
    return token, max(0, int((exp - now).total_seconds()))


def decode_access_token(token: str) -> AccessClaims:
    try:
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        key = _keys().get(kid) if isinstance(kid, str) else None
        if key is None or header.get("alg") != settings.JWT_ALGORITHM:
            raise InvalidAccessToken
        claims = jwt.decode(
            token,
            key,
            algorithms=[settings.JWT_ALGORITHM],  # allowlist; never derived from the token
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": REQUIRED_CLAIMS},
        )
        if not all(isinstance(claims[k], str) for k in ("sub", "sid", "jti")):
            raise InvalidAccessToken
        return AccessClaims(
            user_id=uuid.UUID(str(claims["sub"])),
            session_id=uuid.UUID(str(claims["sid"])),
            jti=uuid.UUID(str(claims["jti"])),
        )
    except InvalidAccessToken:
        raise
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError) as exc:
        raise InvalidAccessToken from exc


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
