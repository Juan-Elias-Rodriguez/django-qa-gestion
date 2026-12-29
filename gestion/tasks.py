"""Tareas en segundo plano (Celery).

Se usa @shared_task para no depender de la instancia de la app de Celery y
evitar importaciones circulares.
"""
import logging
import time

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Count

from .models import (
    CasoDePrueba,
    Defecto,
    EjecucionPrueba,
    EventoAuditoria,
    Proyecto,
)

logger = logging.getLogger(__name__)


@shared_task
def generar_reporte_proyecto(proyecto_id):
    """Arma el reporte de un proyecto. Simula un proceso largo (espera)."""
    time.sleep(settings.TAREA_DEMORA_SEGUNDOS)
    try:
        proyecto = Proyecto.objects.get(pk=proyecto_id)
    except Proyecto.DoesNotExist:
        logger.warning("Reporte omitido: el proyecto %s no existe.", proyecto_id)
        return None

    casos = CasoDePrueba.objects.filter(proyecto=proyecto)
    ejecuciones = EjecucionPrueba.objects.filter(caso__proyecto=proyecto)
    reporte = {
        "proyecto": proyecto.nombre,
        "casos": casos.count(),
        "ejecuciones": {
            fila["resultado"]: fila["total"]
            for fila in ejecuciones.values("resultado").annotate(
                total=Count("id")
            )
        },
        "defectos_abiertos": Defecto.objects.filter(
            caso__proyecto=proyecto, estado=Defecto.Estado.ABIERTO
        ).count(),
    }
    EventoAuditoria.objects.create(
        modelo="Proyecto",
        objeto_id=proyecto.pk,
        descripcion=(
            f"Reporte generado: {reporte['casos']} casos, "
            f"{reporte['defectos_abiertos']} defectos abiertos"
        ),
    )
    logger.info("Reporte generado para %s: %s", proyecto.nombre, reporte)
    return reporte


@shared_task
def notificar_ejecucion_fallida(ejecucion_id):
    """Avisa por correo (simulado) al responsable que una ejecución falló."""
    time.sleep(settings.TAREA_DEMORA_SEGUNDOS)
    try:
        ejecucion = EjecucionPrueba.objects.select_related(
            "caso__proyecto__responsable"
        ).get(pk=ejecucion_id)
    except EjecucionPrueba.DoesNotExist:
        logger.warning("Aviso omitido: la ejecución %s no existe.", ejecucion_id)
        return None

    responsable = ejecucion.caso.proyecto.responsable
    if responsable is None or not responsable.email:
        logger.info(
            "Ejecución %s fallida sin responsable con correo; no se envía aviso.",
            ejecucion_id,
        )
        return None

    enviados = send_mail(
        subject=f"[QA Gestión] Falló {ejecucion.caso.codigo}",
        message=(
            f"El caso {ejecucion.caso.codigo} ({ejecucion.caso.titulo}) "
            f"falló el {ejecucion.fecha_ejecucion}.\n"
            f"Observaciones: {ejecucion.observaciones}"
        ),
        from_email=None,
        recipient_list=[responsable.email],
    )
    logger.info("Aviso de ejecución fallida enviado a %s", responsable.email)
    return enviados


@shared_task
def resumen_diario_defectos():
    """Tarea programada con celery-beat: resumen de defectos abiertos."""
    filas = (
        Defecto.objects.filter(estado=Defecto.Estado.ABIERTO)
        .values("severidad")
        .annotate(total=Count("id"))
        .order_by("severidad")
    )
    resumen = {fila["severidad"]: fila["total"] for fila in filas}
    total = sum(resumen.values())
    EventoAuditoria.objects.create(
        modelo="Defecto",
        objeto_id=0,
        descripcion=f"Resumen diario: {total} defectos abiertos {resumen}"[:300],
    )
    logger.info("Resumen diario de defectos abiertos: %s", resumen)
    return resumen
