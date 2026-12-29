#!/bin/sh
# Prepara la app antes de arrancar. Solo el servicio web migra (RUN_MIGRATIONS=1).
set -e

if [ "$RUN_MIGRATIONS" = "1" ]; then
    echo "[entrypoint] Aplicando migraciones..."
    python manage.py migrate --noinput

    echo "[entrypoint] Creando roles..."
    python manage.py crear_roles

    echo "[entrypoint] Recolectando archivos estáticos..."
    python manage.py collectstatic --noinput

    # Superusuario inicial: solo si hay credenciales en el entorno (.env).
    if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
        python manage.py createsuperuser --noinput \
            --email "${DJANGO_SUPERUSER_EMAIL:-admin@example.com}" 2>/dev/null \
            && echo "[entrypoint] Superusuario creado." \
            || echo "[entrypoint] El superusuario ya existía."
    fi
fi

exec "$@"
