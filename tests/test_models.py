import datetime

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from gestion.models import CasoDePrueba, EjecucionPrueba, EventoAuditoria
from tests.factories import (
    CasoDePruebaFactory,
    DefectoFactory,
    EjecucionPruebaFactory,
    ProyectoFactory,
    UserFactory,
)

pytestmark = pytest.mark.django_db


def test_proyecto_se_guarda_con_fechas_automaticas():
    proyecto = ProyectoFactory(nombre="Tienda online")
    proyecto.refresh_from_db()
    assert proyecto.nombre == "Tienda online"
    assert proyecto.created_at is not None
    assert proyecto.updated_at >= proyecto.created_at
    assert str(proyecto) == "Tienda online"


def test_codigo_de_caso_es_unico_por_proyecto():
    caso = CasoDePruebaFactory(codigo="TC-900")
    with pytest.raises(IntegrityError), transaction.atomic():
        CasoDePruebaFactory(proyecto=caso.proyecto, codigo="TC-900")
    # En otro proyecto el mismo código es válido.
    CasoDePruebaFactory(codigo="TC-900")
    assert CasoDePrueba.objects.filter(codigo="TC-900").count() == 2


def test_ejecucion_fallida_exige_observaciones():
    ejecucion = EjecucionPruebaFactory.build(
        resultado=EjecucionPrueba.Resultado.FALLIDO, observaciones=""
    )
    with pytest.raises(ValidationError) as error:
        ejecucion.full_clean()
    assert "observaciones" in error.value.message_dict


def test_defecto_no_acepta_ejecucion_de_otro_caso():
    ejecucion = EjecucionPruebaFactory()
    defecto = DefectoFactory.build(caso=CasoDePruebaFactory(), ejecucion=ejecucion)
    with pytest.raises(ValidationError) as error:
        defecto.full_clean()
    assert "ejecucion" in error.value.message_dict


def test_borrar_proyecto_elimina_casos_y_borrar_usuario_conserva_proyecto():
    responsable = UserFactory()
    proyecto = ProyectoFactory(responsable=responsable)
    CasoDePruebaFactory(proyecto=proyecto)

    responsable.delete()
    proyecto.refresh_from_db()
    assert proyecto.responsable is None

    proyecto.delete()
    assert CasoDePrueba.objects.count() == 0


def test_creacion_de_defecto_genera_evento_de_auditoria():
    defecto = DefectoFactory()
    evento = EventoAuditoria.objects.get(modelo="Defecto")
    assert evento.objeto_id == defecto.pk


def test_ejecucion_guarda_la_fecha_indicada():
    ejecucion = EjecucionPruebaFactory(fecha_ejecucion=datetime.date(2026, 12, 1))
    ejecucion.refresh_from_db()
    assert ejecucion.fecha_ejecucion == datetime.date(2026, 12, 1)
