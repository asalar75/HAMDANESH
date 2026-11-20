"""Celery application (P-04). Redis is the broker; no result backend unless configured."""

from celery import Celery

# DJANGO_SETTINGS_MODULE must come from the environment: setting a default here would run
# before config.wsgi/asgi and silently override their production default.
app = Celery("hamdanesh")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
