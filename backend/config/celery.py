"""Celery application (P-04). Redis is the broker; no result backend unless configured."""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

app = Celery("hamdanesh")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
