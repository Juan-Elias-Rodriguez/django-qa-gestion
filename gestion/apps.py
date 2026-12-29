from django.apps import AppConfig


class GestionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "gestion"
    verbose_name = "Gestión de pruebas QA"

    def ready(self):
        # Registra las señales de auditoría al iniciar la app.
        from . import signals  # noqa: F401
