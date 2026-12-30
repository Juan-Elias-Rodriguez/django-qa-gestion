# QA Gestión: panel de administración para pruebas de software

Proyecto Django de la **Pre-entrega 1 (Arquitectura y Modelos)** la **Pre-entrega 2 (vistas, templates y acceso por roles)** y la **Entrega parcial del Módulo 3 (API REST, tareas asíncronas y pruebas)**. Es la base de un
sistema para que un equipo de QA organice sus proyectos, casos de prueba,
ejecuciones y defectos desde un panel de administración profesional.

Certificado del workshop y notas de cada entrega: [`NOTAS.md`](NOTAS.md) y [`certificado/`](certificado/Certificado_Desarrollo_web_con_Django_intermedio_2026.pdf).

## Dominio de datos

Elegí el dominio de la gestión de pruebas porque es el trabajo que hago como QA.
Los modelos se relacionan así:

```
Proyecto 1 ──< CasoDePrueba 1 ──< EjecucionPrueba
                     │                    │
                     └──────< Defecto >───┘ (la ejecución es opcional)

EventoAuditoria  (registro generado por señales)
```

| Modelo | Qué representa | Relaciones y `on_delete` |
|---|---|---|
| `Proyecto` | Sistema bajo prueba | `responsable` → User (`SET_NULL`, `related_name="proyectos_a_cargo"`) |
| `CasoDePrueba` | Caso con pasos y resultado esperado | `proyecto` → Proyecto (`CASCADE`, `related_name="casos"`) |
| `EjecucionPrueba` | Resultado de ejecutar un caso en una fecha | `caso` → CasoDePrueba (`CASCADE`, `related_name="ejecuciones"`); `ejecutado_por` → User (`SET_NULL`) |
| `Defecto` | Falla detectada | `caso` → CasoDePrueba (`CASCADE`, `related_name="defectos"`); `ejecucion` → EjecucionPrueba (`SET_NULL`, opcional) |
| `EventoAuditoria` | Bitácora de creaciones | Sin relaciones; la llenan las señales |

Criterio de `on_delete`: lo que no tiene sentido sin su padre se borra en cascada
(casos de un proyecto); el historial que debe sobrevivir al usuario que lo generó
conserva el registro y deja el usuario vacío (`SET_NULL`).

## Qué incluye

- **Auditoría de fechas:** la clase abstracta `core.models.TimeStampedModel`
  agrega `created_at` y `updated_at` y la heredan todos los modelos.
- **Validaciones:** una ejecución fallida o bloqueada exige observaciones; un
  defecto no puede apuntar a una ejecución de otro caso; el código del caso es
  único dentro de cada proyecto (`UniqueConstraint`). Todos los campos tienen
  `verbose_name` y `help_text`.
- **Admin:** `@admin.register` en cada modelo con `list_display`, `list_filter`,
  `search_fields`, `list_editable`, `TabularInline` (casos dentro del proyecto y
  ejecuciones dentro del caso) y tres actions masivas: *marcar casos como listos*,
  *marcar casos como obsoletos* y *marcar defectos como resueltos*. El admin solo
  muestra y edita; no tiene lógica de negocio.
- **Señales:** `gestion/signals.py` (conectado en `GestionConfig.ready()`) usa
  `post_save` para registrar por consola y en `EventoAuditoria` cuándo se crea un
  proyecto, caso, ejecución o defecto. No audita su propio modelo, así que no
  entra en bucle. La auditoría es de solo lectura en el admin.
- **Configuración por entorno:** `config/settings/base.py` y `local.py`. La clave
  secreta y los datos de PostgreSQL salen de variables de entorno. El `.env` está en
  `.gitignore` y se provee `.env.example`.

## Pre-entrega 2: vistas, templates y roles

- **Usuario personalizado:** `users.CustomUser` (hereda de `AbstractUser`, suma
  `cargo` y `telefono`) configurado en `AUTH_USER_MODEL`. Está registrado en el
  admin con una sección *Perfil*.
- **Plantillas:** `templates/base.html` con bloques `title`, `extra_css`,
  `content` y `extra_js`, y navbar y footer reutilizables en `templates/includes/`.
  Los estilos y scripts se cargan con `{% load static %}` y `{% static %}`.
  Las plantillas de cada app van en su carpeta (`templates/gestion/`).
- **Vistas basadas en clases** (`gestion/views.py`): `ProyectoListView` y
  `ProyectoDetailView` con `LoginRequiredMixin`; `ProyectoCreateView` y
  `ProyectoUpdateView` con `LoginRequiredMixin` + `PermissionRequiredMixin`
  (`gestion.add_proyecto` y `gestion.change_proyecto`).
- **Roles:** el comando `python manage.py crear_roles` crea el grupo **Editor**
  (ver, crear y editar proyectos y casos). Un usuario sin sesión va al login; con
  sesión pero sin el permiso recibe un 403 con plantilla propia.
- **URLs:** cada app define las suyas (`gestion/urls.py`, con `app_name`) y el
  proyecto las incluye en `config/urls.py`. El login y logout usan
  `django.contrib.auth.urls` bajo `/cuentas/`.

| Ruta | Vista | Acceso |
|---|---|---|
| `/` | Listado de proyectos | Usuario con sesión |
| `/proyectos/<id>/` | Detalle | Usuario con sesión |
| `/proyectos/nuevo/` | Alta | Permiso `add_proyecto` |
| `/proyectos/<id>/editar/` | Edición | Permiso `change_proyecto` |

## Entrega parcial: API REST, Celery y pytest

- **API REST (DRF)** bajo `/api/v1/`: cuatro `ModelViewSet` registrados en un
  `DefaultRouter` (`proyectos`, `casos`, `ejecuciones`, `defectos`) con CRUD
  completo, búsqueda y ordenamiento. Los serializers viven en
  `gestion/serializers.py` y validan las mismas reglas del modelo (ejecución
  fallida con observaciones, defecto con ejecución de su caso). Los ViewSets usan
  `select_related` y `annotate` para evitar consultas N+1.
- **Seguridad:** `IsAuthenticated` + `DjangoModelPermissions`. Hace falta sesión
  para todo y, para escribir, el permiso del modelo: los permisos del grupo
  **Editor** (ver, crear y editar) valen igual en las vistas y en la API. Sin
  sesión la API responde 403; sin el permiso, también (por ejemplo, borrar).
- **Celery + Redis** (`config/celery.py`, `gestion/tasks.py`, todo con
  `@shared_task`):
  - `generar_reporte_proyecto`: se dispara con `.delay()` desde
    `POST /api/v1/proyectos/<id>/reporte/`, que responde 202 sin esperar.
  - `notificar_ejecucion_fallida`: la encola con `.delay()` una señal
    `post_save` (dentro de `transaction.on_commit`) cuando se crea una ejecución
    fallida; envía un correo simulado al responsable.
  - `resumen_diario_defectos`: tarea programada con **celery-beat**
    (`CELERY_BEAT_SCHEDULE`, todos los días a las 8:00).
  - Las dos primeras simulan un proceso largo esperando `TAREA_DEMORA_SEGUNDOS`.
- **Variables de entorno:** `REDIS_URL`, `TAREA_DEMORA_SEGUNDOS` y `EMAIL_BACKEND`
  se leen del `.env` (ver `.env.example`); nada va en el código.

### Endpoints

| Recurso | Ruta | Métodos |
|---|---|---|
| Proyectos | `/api/v1/proyectos/` | GET, POST, PUT, PATCH, DELETE |
| Reporte (asíncrono) | `/api/v1/proyectos/<id>/reporte/` | POST (202) |
| Casos de prueba | `/api/v1/casos/` | GET, POST, PUT, PATCH, DELETE |
| Ejecuciones | `/api/v1/ejecuciones/` | GET, POST, PUT, PATCH, DELETE |
| Defectos | `/api/v1/defectos/` | GET, POST, PUT, PATCH, DELETE |

Con el servidor levantado, la API navegable está en http://127.0.0.1:8000/api/v1/
(se inicia sesión en `/api-auth/login/`).

## Despliegue con Docker (Entrega final)

Todo el sistema corre en contenedores y se levanta con un solo comando.

| Servicio | Imagen | Función |
|---|---|---|
| `db` | postgres:16-alpine | Base de datos con volumen persistente `pgdata` |
| `redis` | redis:7-alpine | Broker de Celery |
| `web` | build del Dockerfile (python:3.12-slim) | Django con **Gunicorn** (3 workers) |
| `worker` | misma imagen | Worker de Celery |
| `beat` | misma imagen | Tareas programadas de Celery |
| `nginx` | nginx:1.27-alpine | Proxy inverso en el puerto 80; sirve `/static/` y `/media/` |

Redes: `backend` (interna, sin salida a Internet: db, redis, web, worker, beat) y
`frontend` (nginx y web). Solo Nginx publica un puerto al exterior.

### Pasos

```bash
# 1. Generar el .env con secretos aleatorios (no se sube a Git)
bash scripts/generar_env.sh

# 2. Construir y levantar todo
docker compose up --build

# 3. Ejecutar la suite de pruebas dentro del contenedor
docker compose exec web pytest
```

La app queda en http://localhost/ y el admin en http://localhost/admin/.
El usuario inicial (`admin`) y su contraseña salen del `.env`.

### Configuración de producción

- `config/settings/production.py`: `DEBUG = False`, `ALLOWED_HOSTS` obligatorio por variable de entorno, cabeceras de seguridad.
- Secretos solo en `.env` (ignorado por Git); `docker-compose.yml` no contiene contraseñas.
- El `entrypoint` del servicio `web` aplica migraciones, crea los roles y ejecuta `collectstatic`.
- Con HTTPS real se activa `DJANGO_SECURE_SSL=True` (redirección, cookies seguras y HSTS).

## Desarrollo

### Redis

Celery usa Redis como broker. Si no lo tenés instalado, levantalo con Docker:

```bash
docker run --name redis-qa -p 6379:6379 -d redis:7
```

### Worker y beat de Celery

En terminales separadas, con el entorno virtual activo:

```bash
# Worker: ejecuta las tareas
celery -A config worker -l info          # En Windows agregá: --pool=solo

# Beat: dispara las tareas programadas
celery -A config beat -l info

# Para ver beat en acción sin esperar a las 8:00 (cada 10 segundos):
RESUMEN_DIARIO_CADA_SEGUNDOS=10 celery -A config beat -l info
```

### Tests

Las pruebas usan `pytest`, `pytest-django` y `factory_boy` (`pytest.ini` en la
raíz, fábricas en `tests/factories.py`):

```bash
pytest                      # usa PostgreSQL (variables DB_* del .env)
USE_SQLITE=1 pytest         # opcional: base en memoria, sin PostgreSQL
pytest tests                # solo las pruebas de la entrega (27)
```

Las pruebas no necesitan Redis ni worker: en `config/settings/test.py` las
tareas se ejecutan en el mismo proceso (`CELERY_TASK_ALWAYS_EAGER`).

Qué verifican (`tests/`): que los modelos guardan datos y respetan sus
restricciones; que la API responde 200, 201, 204, 400 y 403 según el caso
(anónimo, usuario sin rol, Editor y administrador); que el listado no tiene
problema de N+1 consultas; que la señal encola la tarea con `.delay()` solo
cuando la ejecución falla; el contenido del reporte, el correo al responsable, el
resumen diario y que beat tiene la tarea programada.

### Evidencia de ejecución real

Probado con PostgreSQL 16, Redis 7, un worker y beat (con
`RESUMEN_DIARIO_CADA_SEGUNDOS=5`) y una espera simulada de 2 segundos:

```
delay() devolvió en 0.124 s, task_id=35f86751-...
crear ejecucion fallida tardó 0.006 s (el aviso por correo va a Celery)

[worker]  Task gestion.tasks.generar_reporte_proyecto[35f86751-...] received
[worker]  Reporte generado para Demo Celery: {'casos': 1, 'ejecuciones': {'fallido': 1}, ...}
[worker]  Task generar_reporte_proyecto succeeded in 2.01s
[worker]  Aviso de ejecución fallida enviado a resp@example.com
[beat]    Scheduler: Sending due task resumen-diario-de-defectos (cada 5 s)
```

La petición vuelve enseguida y el worker termina la tarea de 2 segundos aparte:
el hilo principal de Django no se bloquea. Resultado de las pruebas: 50 pasaron
(`pytest`, 27 de `tests/` y 23 de `gestion/tests/`) y `flake8` no marca nada.

## Estructura

```
config/settings/   base.py, local.py y test.py (+ celery.py)
core/              TimeStampedModel (clase abstracta común)
users/             CustomUser, admin y comando crear_roles
gestion/           models, views, serializers, api_views, tasks, signals, tests
tests/             pytest + factory_boy (factories.py, conftest.py)
templates/         base.html, includes/, registration/, gestion/
static/            css/ y js/
```

## Cómo levantar el proyecto

Requisitos: Python 3.11 o superior y PostgreSQL.

```bash
# 1. Entorno virtual e instalación
python -m venv .venv
source .venv/bin/activate        # En Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt

# 2. Variables de entorno
cp .env.example .env
# Editá .env: poné tu DJANGO_SECRET_KEY y los datos de tu PostgreSQL.
# Para generar una clave:
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Si no tenés PostgreSQL instalado, podés levantar uno con Docker (usá la misma
contraseña que pusiste en `DB_PASSWORD`):

```bash
docker run --name pg-qa -e POSTGRES_PASSWORD=<tu-password> -e POSTGRES_DB=qa_gestion -p 5432:5432 -d postgres:16
```

```bash
# 3. Migraciones, roles y superusuario
python manage.py migrate
python manage.py crear_roles
python manage.py createsuperuser

# 4. Servidor de desarrollo
python manage.py runserver
```

Entrá a http://127.0.0.1:8000/admin/ con el superusuario.

## Pruebas y calidad

```bash
python manage.py check
python manage.py makemigrations --check --dry-run   # no debe detectar cambios
python manage.py test                               # 23 pruebas (unittest)
```

Las pruebas cubren: fechas automáticas, restricciones y validaciones, `on_delete`,
señales (evento y log), registro del admin, inlines, listados, actions y la
seguridad de las vistas (redirección al login, 403 sin permiso, acceso del rol
Editor y navbar heredado).

Para probar los roles a mano: entrá al admin, creá un usuario y agregalo al grupo
**Editor**; con ese usuario vas a ver *Nuevo proyecto* y *Editar*. Un usuario sin
el grupo recibe un 403 al abrir `/proyectos/nuevo/`.

Resultado verificado antes de entregar (Python 3.13, Django 6.1, PostgreSQL 16):
migraciones aplicadas sin errores, `check` sin problemas, pruebas OK y código
sin observaciones de `flake8` (PEP8, líneas de hasta 88 caracteres).

## Próximos pasos

Contenedores con Docker Compose (Django, PostgreSQL, Redis y Celery), Nginx y
despliegue.
