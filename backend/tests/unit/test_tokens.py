import uuid
from datetime import timedelta

import jwt
import pytest
from django.utils import timezone

from apps.identity.services import tokens

pytestmark = pytest.mark.unit
UID, SID = uuid.uuid4(), uuid.uuid4()


def encode(settings, payload=None, key=None, alg="HS256", headers=None):
    now = timezone.now()
    base = {
        "sub": str(UID),
        "sid": str(SID),
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "jti": str(uuid.uuid4()),
    }
    base.update(payload or {})
    base = {k: v for k, v in base.items() if v is not None}
    return jwt.encode(
        base,
        key or settings.JWT_SIGNING_KEY,
        algorithm=alg,
        headers=headers if headers is not None else {"kid": settings.JWT_KEY_ID},
    )


def test_roundtrip_and_minimal_claims(settings):
    token, ttl = tokens.issue_access_token(user_id=UID, session_id=SID)
    claims = tokens.decode_access_token(token)
    assert (claims.user_id, claims.session_id) == (UID, SID) and ttl == 900
    payload = jwt.decode(token, options={"verify_signature": False})
    assert set(payload) == {"sub", "sid", "iat", "exp", "iss", "aud", "jti"}
    assert payload["exp"] - payload["iat"] == 900
    assert jwt.get_unverified_header(token) == {
        "alg": "HS256",
        "typ": "JWT",
        "kid": settings.JWT_KEY_ID,
    }


def test_ttl_is_configurable(settings):
    settings.ACCESS_TOKEN_TTL_SECONDS = 60
    token, ttl = tokens.issue_access_token(user_id=UID, session_id=SID)
    payload = jwt.decode(token, options={"verify_signature": False})
    assert ttl == 60 and payload["exp"] - payload["iat"] == 60


def test_expired_is_rejected(settings):
    past = timezone.now() - timedelta(minutes=10)
    token = encode(settings, {"iat": past, "exp": past + timedelta(minutes=1)})
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(token)


def test_bad_signature_is_rejected(settings):
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(encode(settings, key="x" * 40))


@pytest.mark.parametrize("claim", ["iss", "aud"])
def test_wrong_issuer_or_audience_is_rejected(settings, claim):
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(encode(settings, {claim: "someone-else"}))


@pytest.mark.parametrize("missing", ["sub", "sid", "iat", "exp", "iss", "aud", "jti"])
def test_missing_required_claim_is_rejected(settings, missing):
    token = encode(settings, {missing: None})
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(token)


@pytest.mark.parametrize("claim", ["sub", "sid", "jti"])
def test_non_uuid_or_wrong_type_claims_are_rejected(settings, claim):
    for bad in ("not-a-uuid", 12345):
        with pytest.raises(tokens.InvalidAccessToken):
            tokens.decode_access_token(encode(settings, {claim: bad}))


def test_alg_none_is_rejected(settings):
    now = timezone.now()
    unsigned = jwt.encode(
        {
            "sub": str(UID),
            "sid": str(SID),
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "iss": settings.JWT_ISSUER,
            "aud": settings.JWT_AUDIENCE,
            "jti": str(uuid.uuid4()),
        },
        None,
        algorithm="none",
        headers={"kid": settings.JWT_KEY_ID},
    )
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(unsigned)


@pytest.mark.parametrize("alg", ["HS384", "HS512"])
def test_other_hmac_algorithms_are_not_allowlisted(settings, alg):
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(encode(settings, alg=alg))


def test_unknown_or_missing_kid_is_rejected(settings):
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(encode(settings, headers={"kid": "nope"}))
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(encode(settings, headers={}))


@pytest.mark.parametrize("garbage", ["", "abc", "a.b.c", "....", "Bearer x"])
def test_garbage_is_rejected(garbage):
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(garbage)


def test_key_rotation_previous_key_verifies_until_removed(settings):
    old_key = "previous-signing-key-0123456789-abcdefghij"
    old_token = encode(settings, key=old_key, headers={"kid": "old1"})
    with pytest.raises(tokens.InvalidAccessToken):
        tokens.decode_access_token(old_token)
    settings.JWT_PREVIOUS_KEYS = {"old1": old_key}
    assert tokens.decode_access_token(old_token).session_id == SID
    # New tokens are always signed with the current key/kid.
    new, _ = tokens.issue_access_token(user_id=UID, session_id=SID)
    assert jwt.get_unverified_header(new)["kid"] == settings.JWT_KEY_ID


def test_signing_key_is_not_django_secret_key(settings):
    assert settings.JWT_SIGNING_KEY != settings.SECRET_KEY
    with pytest.raises(tokens.InvalidAccessToken):  # a token signed with SECRET_KEY is refused
        tokens.decode_access_token(encode(settings, key=settings.SECRET_KEY + "-" * 40))


def test_refresh_token_properties():
    a, b = tokens.new_refresh_token(), tokens.new_refresh_token()
    assert a != b and len(a) >= 64
    h = tokens.hash_refresh_token(a)
    assert len(h) == 64 and h != a and h == tokens.hash_refresh_token(a)
