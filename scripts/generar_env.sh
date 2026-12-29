#!/bin/sh
# Genera un .env para Docker con secretos aleatorios (no pisa uno existente).
# Uso: bash scripts/generar_env.sh
set -e

if [ -f .env ]; then
    echo "Ya existe un .env: no se modifica."
    exit 0
fi

aleatorio() { openssl rand -hex "$1"; }

cat > .env <<ENV
DJANGO_SECRET_KEY=$(aleatorio 32)
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost,http://127.0.0.1
DJANGO_SECURE_SSL=False

DB_NAME=qa_gestion
DB_USER=qa_user
DB_PASSWORD=$(aleatorio 16)
DB_HOST=db
DB_PORT=5432

REDIS_URL=redis://redis:6379/0
TAREA_DEMORA_SEGUNDOS=5
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend

DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_EMAIL=admin@example.com
DJANGO_SUPERUSER_PASSWORD=$(aleatorio 8)
ENV

chmod 600 .env 2>/dev/null || true
echo ".env creado con secretos aleatorios."
echo "Usuario del admin: admin. La contraseña está en la última línea del .env."
