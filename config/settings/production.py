"""Configuración de producción (usada dentro de los contenedores).

Todo lo sensible sale de variables de entorno (archivo .env). DEBUG está
siempre apagado y ALLOWED_HOSTS es obligatorio y restringido.
"""
import os

from .base import *  # noqa: F401,F403
from .base import BASE_DIR, env_bool, env_requerida

DEBUG = False

# Hosts permitidos, separados por coma. Sin valor por defecto a propósito.
ALLOWED_HOSTS = [
    host.strip()
    for host in env_requerida("DJANGO_ALLOWED_HOSTS").split(",")
    if host.strip()
]

# Orígenes de confianza para formularios (CSRF) detrás del proxy.
CSRF_TRUSTED_ORIGINS = [
    origen.strip()
    for origen in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origen.strip()
]

# Archivos estáticos y media: los sirve Nginx, no Django.
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = BASE_DIR / "media"

# Detrás de Nginx. Con HTTPS real se activa DJANGO_SECURE_SSL=True.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
if env_bool("DJANGO_SECURE_SSL", False):
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
