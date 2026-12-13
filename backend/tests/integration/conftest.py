import pytest


@pytest.fixture(autouse=True)
def _clear_outbox_handlers():
    from apps.common.services import outbox

    outbox.clear_handlers()
    yield
    outbox.clear_handlers()
