from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

from core.models import TimeStampedModel


class Proyecto(TimeStampedModel):
    """Producto o sistema que el equipo de QA está probando."""

    nombre = models.CharField(
        "nombre",
        max_length=120,
        unique=True,
        help_text="Nombre único del proyecto o sistema bajo prueba.",
    )
    descripcion = models.TextField(
        "descripción",
        blank=True,
        help_text="Alcance y objetivo de las pruebas (opcional).",
    )
    activo = models.BooleanField(
        "activo",
        default=True,
        help_text="Desmarcá para archivar el proyecto sin borrarlo.",
    )
    responsable = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="responsable",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="proyectos_a_cargo",
        help_text="Persona de QA a cargo. Si se elimina el usuario, queda vacío.",
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "proyecto"
        verbose_name_plural = "proyectos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre

    def get_absolute_url(self):
        return reverse("gestion:proyecto_detail", args=[self.pk])


class CasoDePrueba(TimeStampedModel):
    """Caso de prueba manual o automatizable de un proyecto."""

    class Prioridad(models.TextChoices):
        ALTA = "alta", "Alta"
        MEDIA = "media", "Media"
        BAJA = "baja", "Baja"

    class Estado(models.TextChoices):
        BORRADOR = "borrador", "Borrador"
        LISTO = "listo", "Listo para ejecutar"
        OBSOLETO = "obsoleto", "Obsoleto"

    proyecto = models.ForeignKey(
        Proyecto,
        verbose_name="proyecto",
        on_delete=models.CASCADE,
        related_name="casos",
        help_text="Si se elimina el proyecto, se eliminan sus casos.",
    )
    codigo = models.CharField(
        "código",
        max_length=20,
        help_text="Identificador dentro del proyecto, por ejemplo TC-001.",
    )
    titulo = models.CharField("título", max_length=200)
    precondiciones = models.TextField(
        "precondiciones",
        blank=True,
        help_text="Estado necesario antes de ejecutar el caso (opcional).",
    )
    pasos = models.TextField(
        "pasos",
        help_text="Pasos a seguir, uno por línea.",
    )
    resultado_esperado = models.TextField("resultado esperado")
    prioridad = models.CharField(
        "prioridad",
        max_length=10,
        choices=Prioridad.choices,
        default=Prioridad.MEDIA,
    )
    estado = models.CharField(
        "estado",
        max_length=10,
        choices=Estado.choices,
        default=Estado.BORRADOR,
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "caso de prueba"
        verbose_name_plural = "casos de prueba"
        ordering = ["proyecto__nombre", "codigo"]
        constraints = [
            models.UniqueConstraint(
                fields=["proyecto", "codigo"],
                name="caso_codigo_unico_por_proyecto",
            ),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.titulo}"


class EjecucionPrueba(TimeStampedModel):
    """Resultado de ejecutar un caso de prueba en una fecha determinada."""

    class Resultado(models.TextChoices):
        APROBADO = "aprobado", "Aprobado"
        FALLIDO = "fallido", "Fallido"
        BLOQUEADO = "bloqueado", "Bloqueado"

    caso = models.ForeignKey(
        CasoDePrueba,
        verbose_name="caso de prueba",
        on_delete=models.CASCADE,
        related_name="ejecuciones",
        help_text="Si se elimina el caso, se elimina su historial.",
    )
    ejecutado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="ejecutado por",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ejecuciones_realizadas",
        help_text="Si se elimina el usuario, se conserva la ejecución.",
    )
    resultado = models.CharField(
        "resultado",
        max_length=10,
        choices=Resultado.choices,
    )
    fecha_ejecucion = models.DateField(
        "fecha de ejecución",
        help_text="Día en que se ejecutó la prueba.",
    )
    observaciones = models.TextField(
        "observaciones",
        blank=True,
        help_text="Obligatorias si el resultado es Fallido o Bloqueado.",
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "ejecución de prueba"
        verbose_name_plural = "ejecuciones de prueba"
        ordering = ["-fecha_ejecucion", "-created_at"]

    def __str__(self):
        return f"{self.caso.codigo} - {self.get_resultado_display()}"

    def clean(self):
        super().clean()
        necesita_detalle = self.resultado in (
            self.Resultado.FALLIDO,
            self.Resultado.BLOQUEADO,
        )
        if necesita_detalle and not self.observaciones.strip():
            raise ValidationError(
                {
                    "observaciones": (
                        "Si la ejecución falla o queda bloqueada, "
                        "describí qué ocurrió."
                    )
                }
            )


class Defecto(TimeStampedModel):
    """Defecto detectado durante una ejecución de prueba."""

    class Severidad(models.TextChoices):
        CRITICA = "critica", "Crítica"
        MAYOR = "mayor", "Mayor"
        MENOR = "menor", "Menor"

    class Estado(models.TextChoices):
        ABIERTO = "abierto", "Abierto"
        RESUELTO = "resuelto", "Resuelto"
        CERRADO = "cerrado", "Cerrado"

    caso = models.ForeignKey(
        CasoDePrueba,
        verbose_name="caso de prueba",
        on_delete=models.CASCADE,
        related_name="defectos",
        help_text="Caso en el que se detectó el defecto.",
    )
    ejecucion = models.ForeignKey(
        EjecucionPrueba,
        verbose_name="ejecución",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="defectos",
        help_text="Ejecución puntual donde apareció (opcional).",
    )
    titulo = models.CharField("título", max_length=200)
    descripcion = models.TextField(
        "descripción",
        help_text="Pasos para reproducir, resultado obtenido y esperado.",
    )
    severidad = models.CharField(
        "severidad",
        max_length=10,
        choices=Severidad.choices,
        default=Severidad.MENOR,
    )
    estado = models.CharField(
        "estado",
        max_length=10,
        choices=Estado.choices,
        default=Estado.ABIERTO,
    )

    class Meta(TimeStampedModel.Meta):
        verbose_name = "defecto"
        verbose_name_plural = "defectos"
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.get_severidad_display()}] {self.titulo}"

    def clean(self):
        super().clean()
        if self.ejecucion_id and self.caso_id:
            if self.ejecucion.caso_id != self.caso_id:
                raise ValidationError(
                    {
                        "ejecucion": (
                            "La ejecución elegida pertenece a otro "
                            "caso de prueba."
                        )
                    }
                )


class EventoAuditoria(TimeStampedModel):
    """Registro de eventos importantes, generado por señales."""

    modelo = models.CharField("modelo", max_length=60)
    objeto_id = models.PositiveBigIntegerField("id del objeto")
    descripcion = models.CharField("descripción", max_length=300)

    class Meta(TimeStampedModel.Meta):
        verbose_name = "evento de auditoría"
        verbose_name_plural = "eventos de auditoría"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.modelo}#{self.objeto_id}: {self.descripcion}"
