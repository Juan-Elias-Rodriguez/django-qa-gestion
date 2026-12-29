# QA Gestión: panel de administración para pruebas de software

Proyecto Django de la **Pre-entrega 1 (Arquitectura y Modelos)**. Es la base de un
sistema para que un equipo de QA organice sus proyectos, casos de prueba,
ejecuciones y defectos desde un panel de administración profesional.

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

## Estructura

```
config/settings/   base.py y local.py
core/              TimeStampedModel (clase abstracta común)
gestion/           models, admin, signals, migrations, tests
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
# 3. Migraciones y superusuario
python manage.py migrate
python manage.py createsuperuser

# 4. Servidor de desarrollo
python manage.py runserver
```

Entrá a http://127.0.0.1:8000/admin/ con el superusuario.

## Pruebas y calidad

```bash
python manage.py check
python manage.py makemigrations --check --dry-run   # no debe detectar cambios
python manage.py test                               # 14 pruebas
```

Las pruebas cubren: fechas automáticas, restricciones y validaciones, `on_delete`,
señales (evento y log), registro del admin, inlines, listados y las actions.

Resultado verificado antes de entregar (Python 3.13, Django 6.1, PostgreSQL 16):
migraciones aplicadas sin errores, `check` sin problemas, 14 pruebas OK y código
sin observaciones de `flake8` (PEP8, líneas de hasta 88 caracteres).

## Próximos pasos del programa

Vistas y templates con roles y permisos, API REST con Celery para reportes y
contenedores con Docker.
