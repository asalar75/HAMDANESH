"""Profile service on real PostgreSQL: atomic audit, rollback, strict failure, locking (M2.6)."""

import threading

import pytest
from django.db import connections

from apps.audit.models import AuditEvent
from apps.audit.services.redaction import PROFILE_FIELD_NAMES, AuditValidationError, sanitize
from apps.common.contracts import audit as port
from apps.identity.models import User
from apps.identity.services import profile
from apps.identity.services.sessions import AccountRestricted
from tests.rbac_helpers import make_user, seed

pytestmark = [pytest.mark.integration, pytest.mark.django_db(transaction=True)]


@pytest.fixture(autouse=True)
def _seed():
    seed()


def events():
    return list(AuditEvent.objects.filter(action="identity.profile.update"))


def test_editable_fields_match_the_audit_allowlist_exactly():
    assert set(profile.EDITABLE_FIELDS) == set(PROFILE_FIELD_NAMES)
    for name in profile.EDITABLE_FIELDS:
        assert sanitize({"changed_fields": name}) == {"changed_fields": name}


@pytest.mark.parametrize(
    "value",
    ["", "country_code", "bio,display_name,x", "first_name,bio", "bio,bio", "status",
     "bio, first_name", "Bio", None, ["bio"], 5, "bio,first_name,last_name,secret-name-value"],
)  # fmt: skip
def test_changed_fields_allowlist_rejects_values_and_unsorted_lists(value):
    with pytest.raises(AuditValidationError):
        sanitize({"changed_fields": value})


def test_update_writes_row_and_event_together_and_returns_changed_names():
    user = make_user()
    updated, changed = profile.update_profile(
        user_id=user.id, changes={"display_name": "Ali", "bio": "b", "locale": "fa"}
    )
    assert changed == ["bio", "display_name"]  # locale already "fa": not a change
    assert updated.display_name == "Ali"
    (e,) = events()
    assert e.metadata == {"changed_fields": "bio,display_name"} and e.actor_user_id == user.id


def test_noop_writes_nothing():
    user = make_user()
    User.objects.filter(id=user.id).update(display_name="x")
    _, changed = profile.update_profile(user_id=user.id, changes={"display_name": "x"})
    assert changed == [] and not events()


@pytest.mark.parametrize(
    "bad", [{"status": "banned"}, {"country_code": "US"}, {"phone_e164": "+98"}, {"is_staff": 1},
            {"avatar_file_id": None}, {"display_name": "ok", "roles": []}],
)  # fmt: skip
def test_service_refuses_non_editable_fields_even_if_the_view_were_bypassed(bad):
    user = make_user()
    before = User.objects.filter(id=user.id).values().get()
    with pytest.raises(profile.ForbiddenField):
        profile.update_profile(user_id=user.id, changes=bad)
    assert User.objects.filter(id=user.id).values().get() == before and not events()


def test_unknown_user_and_restricted_user():
    import uuid

    with pytest.raises(profile.UserNotFound):
        profile.update_profile(user_id=uuid.uuid4(), changes={"bio": "x"})
    user = make_user()
    User.objects.filter(id=user.id).update(status="suspended")
    with pytest.raises(AccountRestricted):
        profile.update_profile(user_id=user.id, changes={"bio": "x"})
    deleted = make_user()
    from django.utils import timezone

    User.objects.filter(id=deleted.id).update(deleted_at=timezone.now())
    with pytest.raises(AccountRestricted):
        profile.update_profile(user_id=deleted.id, changes={"bio": "x"})
    assert not events()


class _Broken:
    def audit_event(self, data):
        raise RuntimeError("audit down")

    def security_event(self, data):
        raise RuntimeError("audit down")


def test_audit_failure_rolls_back_the_profile_change():
    user = make_user()
    old = port.get_sink()
    port.set_sink(_Broken())
    try:
        with pytest.raises(RuntimeError):
            profile.update_profile(user_id=user.id, changes={"display_name": "new"})
    finally:
        port.set_sink(old)
    assert User.objects.get(id=user.id).display_name is None and not events()


def test_outer_rollback_removes_both_change_and_event():
    from django.db import transaction

    user = make_user()
    with pytest.raises(ZeroDivisionError), transaction.atomic():
        profile.update_profile(user_id=user.id, changes={"display_name": "new"})
        1 / 0  # noqa: B018
    assert User.objects.get(id=user.id).display_name is None and not events()


def test_concurrent_updates_serialise_and_events_equal_real_value_transitions():
    """Every worker writes a DISTINCT value, so each serialised update is a real transition:
    the row lock must yield exactly one event per update, none lost or duplicated."""
    user = make_user()
    workers = 6
    barrier, errors = threading.Barrier(workers), []

    def work(i):
        try:
            barrier.wait(10)
            profile.update_profile(user_id=user.id, changes={"display_name": f"name-{i}"})
        except Exception as exc:
            errors.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=work, args=(i,)) for i in range(workers)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert not errors
    assert User.objects.get(id=user.id).display_name in {f"name-{i}" for i in range(workers)}
    assert len(events()) == workers


def test_concurrent_identical_updates_audit_only_the_first_transition():
    user = make_user()
    barrier, errors = threading.Barrier(5), []

    def work():
        try:
            barrier.wait(10)
            profile.update_profile(user_id=user.id, changes={"display_name": "same"})
        except Exception as exc:
            errors.append(exc)
        finally:
            connections.close_all()

    threads = [threading.Thread(target=work) for _ in range(5)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert not errors and len(events()) == 1


def test_read_profile_shape_has_no_sensitive_columns():
    user = make_user()
    data = profile.read_profile(user)
    assert set(data) == {
        "id", "display_name", "first_name", "last_name", "bio", "locale", "timezone",
        "country_code", "phone_verified", "roles", "created_at",
    }  # fmt: skip
    assert user.phone_e164 not in str(data)
