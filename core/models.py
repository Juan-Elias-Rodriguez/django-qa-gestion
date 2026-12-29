from django.db import models


class TimeStampedModel(models.Model):
    """Modelo abstracto que registra cuándo se creó y modificó un objeto.

    Los modelos de negocio heredan de esta clase para tener auditoría
    básica de fechas sin repetir campos.
    """

    created_at = models.DateTimeField(
        "fecha de creación",
        auto_now_add=True,
        editable=False,
        help_text="Se completa automáticamente al crear el registro.",
    )
    updated_at = models.DateTimeField(
        "última modificación",
        auto_now=True,
        editable=False,
        help_text="Se actualiza automáticamente en cada guardado.",
    )

    class Meta:
        abstract = True
        ordering = ["-created_at"]
