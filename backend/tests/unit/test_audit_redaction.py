"""Strict allowlist of audit metadata/details (pure logic; no database). M2.5-R1."""

import uuid

import pytest

from apps.audit.services.redaction import FIELDS, MAX_COUNTER, AuditValidationError, sanitize

OK = {
    "role": "client",
    "attempts": 3,
    "why": "no_permission",
    "change": "grant",
    "request_id": uuid.uuid4(),
    "session_id": str(uuid.uuid4()),
}


def test_allowlisted_keys_and_values_pass_and_uuids_are_stringified():
    out = sanitize(OK)
    assert out["attempts"] == 3 and out["role"] == "client"
    assert out["request_id"] == str(OK["request_id"]) and out["session_id"] == OK["session_id"]


def test_none_and_empty_are_empty():
    assert sanitize(None) == {} and sanitize({}) == {}


@pytest.mark.parametrize(
    "key",
    [
        "note",
        "reason_text",
        "comment",
        "message",
        "email",
        "name",
        "address",
        "username",
        "otp",
        "token",
        "phone",
        "card",
        "x",
        "details",
        "description",
        "Role",
        1,
        None,
    ],
)
def test_unregistered_keys_are_rejected_even_when_innocent_looking(key):
    with pytest.raises(AuditValidationError):
        sanitize({key: "client"})


@pytest.mark.parametrize(
    "key,value",
    [
        # free text / PII in the keys that DO exist
        ("reason", "person@example.com"),
        ("reason", "علی رضایی"),
        ("reason", "Tehran, Valiasr St. 12"),
        ("reason", "resend_cooldown "),  # near-miss of an enum member
        ("why", "because the user asked"),
        ("why", "09121234567"),
        ("via", "admin@corp.ir"),
        ("scope", "otp_request; DROP"),
        ("action", "x"),
        ("change", "Grant"),
        ("role", "person@example.com"),
        ("role", "Bad Role"),
        ("role", "ali"),
        ("role", "tehran"),
        ("role", "john"),
        ("role", "admin"),
        ("role", "t_custom"),
        ("role", "9123456789"),
        ("role", "a" * 49),
        ("role", ""),
        ("role", 5),
        # ids
        ("request_id", "not-a-uuid"),
        ("request_id", "x" * 36),
        ("grant_id", "123456"),
        ("session_id", 12),
        # counters
        ("attempts", -1),
        ("attempts", MAX_COUNTER + 1),
        ("attempts", 123456),
        ("attempts", 9123456789),
        ("attempts", 1.5),
        ("attempts", True),
        ("attempts", "3"),
        ("attempts", None),
        # other types
        ("role", ["client"]),
        ("role", {"a": 1}),
        ("role", b"client"),
        ("why", None),
    ],
)
def test_values_outside_the_per_key_allowlist_are_rejected_without_echo(key, value):
    with pytest.raises(AuditValidationError) as exc:
        sanitize({key: value})
    assert str(value) not in str(exc.value) or str(value) in ("", "x", "5", "12", "None")


def test_every_registered_key_is_documented_as_closed_vocabulary_not_free_text():
    # guard: no registered validator accepts an arbitrary sentence/e-mail/name/address
    samples = ["person@example.com", "Ali Rezaei", "12 Valiasr St", "hello world", "۰۹۱۲۳۴۵۶۷۸۹"]
    for key, validator in FIELDS.items():
        for sample in samples:
            with pytest.raises((ValueError, TypeError)):
                validator(sample)
        assert key.isidentifier()


def test_non_dict_is_rejected():
    for bad in (["a"], "x", 1):
        with pytest.raises(AuditValidationError):
            sanitize(bad)


def test_boundary_counter_values():
    assert sanitize({"attempts": 0}) == {"attempts": 0}
    assert sanitize({"attempts": MAX_COUNTER}) == {"attempts": MAX_COUNTER}


@pytest.mark.parametrize(
    "value",
    [
        "client",
        "expert",
        "verifier",
        "finance_admin",
        "super_admin",
        "org_admin",
        "moderator",
        "support_agent",
        "invalid",
    ],
)
def test_role_accepts_only_catalog_roles_future_roles_and_the_invalid_marker(value):
    assert sanitize({"role": value}) == {"role": value}
