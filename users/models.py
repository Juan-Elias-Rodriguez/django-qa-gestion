from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """Usuario del sistema.

    Extiende AbstractUser para poder sumar datos de perfil sin tener que
    migrar el modelo de usuario más adelante.
    """

    cargo = models.CharField(
        "cargo",
        max_length=80,
        blank=True,
        help_text="Puesto dentro del equipo, por ejemplo QA Analyst.",
    )
    telefono = models.CharField(
        "teléfono",
        max_length=30,
        blank=True,
        help_text="Teléfono de contacto (opcional).",
    )

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.get_full_name() or self.username
