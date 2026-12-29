"""Señales de auditoría.

Se usan solo para efectos secundarios que no afectan la operación
principal: dejar un log en consola y un registro en EventoAuditoria cuando
se crea un objeto importante.
"""
import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import (
    CasoDePrueba,
    Defecto,
    EjecucionPrueba,
    EventoAuditoria,
    Proyecto,
)
from .tasks import notificar_ejecucion_fallida

logger = logging.getLogger("gestion.auditoria")

MODELOS_AUDITADOS = (Proyecto, CasoDePrueba, EjecucionPrueba, Defecto)


def _describir(instance):
    if isinstance(instance, Defecto):
        sev = instance.get_severidad_display().lower()
        return f"Defecto (severidad {sev}): {instance.titulo}"
    return f"Creado: {instance}"


@receiver(post_save)
def registrar_creacion(sender, instance, created, raw=False, **kwargs):
    """Registra la creación de los modelos de negocio auditados."""
    if raw or not created or sender not in MODELOS_AUDITADOS:
        return

    descripcion = _describir(instance)[:300]
    logger.info("%s #%s - %s", sender.__name__, instance.pk, descripcion)
    EventoAuditoria.objects.create(
        modelo=sender.__name__,
        objeto_id=instance.pk,
        descripcion=descripcion,
    )


@receiver(post_save, sender=EjecucionPrueba)
def avisar_ejecucion_fallida(sender, instance, created, raw=False, **kwargs):
    """Delega el aviso por correo a Celery cuando una ejecución falla.

    Se encola recién cuando la transacción se confirma, para que el worker
    encuentre el registro en la base de datos.
    """
    if raw or not created:
        return
    if instance.resultado != EjecucionPrueba.Resultado.FALLIDO:
        return
    transaction.on_commit(
        lambda: notificar_ejecucion_fallida.delay(instance.pk)
    )
