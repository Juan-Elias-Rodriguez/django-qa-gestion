import pytest
from django.core import mail

from gestion.models import Defecto, EjecucionPrueba, EventoAuditoria
from gestion.tasks import (
    generar_reporte_proyecto,
    notificar_ejecucion_fallida,
    resumen_diario_defectos,
)
from tests.factories import (
    CasoDePruebaFactory,
    DefectoFactory,
    EjecucionPruebaFactory,
    ProyectoFactory,
    UserFactory,
)

pytestmark = pytest.mark.django_db


def test_reporte_cuenta_casos_ejecuciones_y_defectos_abiertos():
    proyecto = ProyectoFactory()
    caso = CasoDePruebaFactory(proyecto=proyecto)
    EjecucionPruebaFactory(caso=caso)
    EjecucionPruebaFactory(
        caso=caso,
        resultado=EjecucionPrueba.Resultado.FALLIDO,
        observaciones="No responde",
    )
    DefectoFactory(caso=caso)
    DefectoFactory(caso=caso, estado=Defecto.Estado.CERRADO)

    reporte = generar_reporte_proyecto.delay(proyecto.pk).get()

    assert reporte["casos"] == 1
    assert reporte["ejecuciones"] == {"aprobado": 1, "fallido": 1}
    assert reporte["defectos_abiertos"] == 1
    assert EventoAuditoria.objects.filter(
        modelo="Proyecto", descripcion__startswith="Reporte generado"
    ).exists()


def test_reporte_de_proyecto_inexistente_devuelve_none():
    assert generar_reporte_proyecto(999999) is None


def test_ejecucion_fallida_dispara_la_tarea_con_delay(
    monkeypatch, django_capture_on_commit_callbacks
):
    encoladas = []
    monkeypatch.setattr(
        "gestion.signals.notificar_ejecucion_fallida.delay",
        lambda pk: encoladas.append(pk),
    )
    with django_capture_on_commit_callbacks(execute=True):
        fallida = EjecucionPruebaFactory(
            resultado=EjecucionPrueba.Resultado.FALLIDO,
            observaciones="Error 500",
        )
        EjecucionPruebaFactory()  # aprobada: no debe encolar nada
    assert encoladas == [fallida.pk]


def test_ejecucion_fallida_envia_correo_al_responsable(
    django_capture_on_commit_callbacks,
):
    responsable = UserFactory(email="responsable@example.com")
    caso = CasoDePruebaFactory(proyecto=ProyectoFactory(responsable=responsable))
    with django_capture_on_commit_callbacks(execute=True):
        EjecucionPruebaFactory(
            caso=caso,
            resultado=EjecucionPrueba.Resultado.FALLIDO,
            observaciones="Falla el login",
        )
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["responsable@example.com"]
    assert caso.codigo in mail.outbox[0].subject


def test_aviso_sin_responsable_no_envia_correo():
    ejecucion = EjecucionPruebaFactory(
        caso=CasoDePruebaFactory(proyecto=ProyectoFactory(responsable=None)),
        resultado=EjecucionPrueba.Resultado.FALLIDO,
        observaciones="Falla",
    )
    mail.outbox.clear()
    assert notificar_ejecucion_fallida(ejecucion.pk) is None
    assert mail.outbox == []


def test_resumen_diario_agrupa_defectos_abiertos_por_severidad():
    DefectoFactory(severidad=Defecto.Severidad.CRITICA)
    DefectoFactory(severidad=Defecto.Severidad.CRITICA)
    DefectoFactory(severidad=Defecto.Severidad.MENOR)
    DefectoFactory(estado=Defecto.Estado.CERRADO)
    assert resumen_diario_defectos() == {"critica": 2, "menor": 1}
    assert EventoAuditoria.objects.filter(
        descripcion__startswith="Resumen diario: 3"
    ).exists()


def test_celery_beat_programa_el_resumen_diario():
    from django.conf import settings

    programa = settings.CELERY_BEAT_SCHEDULE["resumen-diario-de-defectos"]
    assert programa["task"] == "gestion.tasks.resumen_diario_defectos"
    assert programa["schedule"] is not None
