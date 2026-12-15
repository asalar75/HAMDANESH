from django.test import RequestFactory

from apps.common import request_context
from apps.common.middleware import RequestIDMiddleware


def test_client_info_is_set_per_request_and_reset_after():
    seen = {}

    def view(request):
        seen["ip"] = request_context.get_client_ip()
        seen["ua"] = request_context.get_user_agent()
        from django.http import HttpResponse

        return HttpResponse("ok")

    req = RequestFactory().get("/x", REMOTE_ADDR="198.51.100.4", HTTP_USER_AGENT="agent/9")
    RequestIDMiddleware(view)(req)
    assert seen == {"ip": "198.51.100.4", "ua": "agent/9"}
    assert request_context.get_client_ip() is None and request_context.get_user_agent() is None


def test_user_agent_is_truncated():
    tokens = request_context.set_client_info("1.2.3.4", "u" * 1000)
    try:
        assert len(request_context.get_user_agent()) == 255
    finally:
        request_context.reset_client_info(tokens)
