"""A real, separate OS process acting as an outbox worker (used by test_outbox_recovery.py).

Protocol (barriers, no sleeps): after claiming one event the worker prints ``CLAIMED`` and blocks
on stdin until the test writes a line (release) or kills the process. When released, the handler
returns normally and the worker prints the counters returned by ``publish_pending()`` as JSON.
"""

import json
import sys

import django

django.setup()

from apps.common.services import outbox  # noqa: E402


def handler(event):
    print("CLAIMED", flush=True)
    sys.stdin.readline()


outbox.register_handler("recovery.test", handler)
print(json.dumps(outbox.publish_pending(batch_size=1)), flush=True)
