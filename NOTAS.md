# Notas del workshop: Desarrollo web con Django (intermedio)

Workshop de Coderhouse, completado el 29 de diciembre de 2026. El certificado está en [`certificado/`](certificado/Certificado_Desarrollo_web_con_Django_intermedio_2026.pdf).

## Qué se construyó

**QA Gestión**, un sistema para que un equipo de QA organice proyectos, casos de prueba, ejecuciones y defectos. Este repositorio es el proyecto de todas las entregas; cada una se puede ver en su commit.

| Entrega | Qué se agregó | Nota de Ticher |
|---|---|---|
| Pre-entrega 1 | Modelos con relaciones, admin profesional y auditoría con señales | 96 % |
| Checkpoint 2 | Vistas, templates y acceso por roles con un usuario personalizado (PDF) | 91 % |
| Entrega parcial del Módulo 3 | API REST con Django REST Framework, Celery con Redis y pruebas con pytest | 95 % (Aprobada) |
| Entrega final | Despliegue con Docker, Gunicorn y Nginx, y configuración de producción | 90 % (Aprobada) |

Ejercicios por unidad:

| Unidad | Tema | Nota |
|---|---|---|
| 1 | Testing con pytest-django, factory_boy y cobertura | 88 % |
| 2 | API REST con Django REST Framework | 95 % |

## Qué se aprendió

- **Modelar el dominio:** relaciones entre modelos, criterio de `on_delete`, validaciones y una clase abstracta para fechas de auditoría.
- **Admin profesional:** `list_display`, filtros, búsqueda, inlines y acciones masivas, sin lógica de negocio en el admin.
- **Señales:** registrar eventos de auditoría con `post_save` sin entrar en bucle.
- **Acceso por roles:** usuario personalizado, vistas protegidas y templates con archivos estáticos.
- **API REST con DRF:** `ModelViewSet`, router, serializers y permisos, evitando consultas N+1 con `select_related` y `annotate`.
- **Tareas en segundo plano:** Celery con Redis, tareas disparadas desde señales y tareas programadas con beat.
- **Pruebas:** pytest, factory_boy y cobertura.
- **Producción:** configuración separada por entorno, secretos en variables de entorno, Docker Compose, Gunicorn y Nginx.

## Uso de IA

El proyecto se desarrolló con ayuda de Claude (asistente de IA de Anthropic): escribió y probó el código, y ayudó con la documentación. Las decisiones, las ejecuciones en mi computadora y las entregas las hice yo.
