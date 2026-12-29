"""Instancia de Celery del proyecto."""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")

app = Celery("config")
# Lee toda la configuración CELERY_* de settings.
app.config_from_object("django.conf:settings", namespace="CELERY")
# Busca tasks.py en cada app instalada.
app.autodiscover_tasks()
