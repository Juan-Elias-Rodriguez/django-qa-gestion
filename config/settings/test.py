"""Configuración para las pruebas automáticas (pytest)."""
import os

os.environ.setdefault("DJANGO_SECRET_KEY", "clave-solo-para-pruebas")

from .base import *  # noqa: E402,F401,F403

DEBUG = False
ALLOWED_HOSTS = ["testserver", "localhost"]

# Tareas síncronas y sin esperas: no hace falta Redis para correr los tests.
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
TAREA_DEMORA_SEGUNDOS = 0
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# Por defecto usa PostgreSQL (variables DB_* del .env). Con USE_SQLITE=1 corre
# en memoria, sin servicios externos.
if os.environ.get("USE_SQLITE") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
