import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from gestion.models import EjecucionPrueba, Proyecto
from tests.factories import (
    CasoDePruebaFactory,
    DefectoFactory,
    EjecucionPruebaFactory,
    ProyectoFactory,
)

pytestmark = pytest.mark.django_db

URL_PROYECTOS = "/api/v1/proyectos/"


def datos_proyecto(**extra):
    datos = {"nombre": "App móvil", "descripcion": "Regresión", "activo": True}
    datos.update(extra)
    return datos


def test_anonimo_recibe_403_en_lectura_y_escritura(cliente):
    assert cliente.get(URL_PROYECTOS).status_code == 403
    respuesta = cliente.post(URL_PROYECTOS, datos_proyecto(), format="json")
    assert respuesta.status_code == 403


def test_usuario_autenticado_lista_proyectos_200(cliente_normal):
    ProyectoFactory.create_batch(3)
    respuesta = cliente_normal.get(URL_PROYECTOS)
    assert respuesta.status_code == 200
    assert respuesta.data["count"] == 3
    assert "total_casos" in respuesta.data["results"][0]


def test_usuario_sin_rol_no_puede_crear_403(cliente_normal):
    respuesta = cliente_normal.post(URL_PROYECTOS, datos_proyecto(), format="json")
    assert respuesta.status_code == 403
    assert Proyecto.objects.count() == 0


def test_editor_crea_proyecto_201(cliente_editor):
    respuesta = cliente_editor.post(URL_PROYECTOS, datos_proyecto(), format="json")
    assert respuesta.status_code == 201
    assert respuesta.data["nombre"] == "App móvil"
    assert respuesta.data["total_casos"] == 0
    assert Proyecto.objects.filter(nombre="App móvil").exists()


def test_editor_actualiza_con_put_y_patch(cliente_editor):
    proyecto = ProyectoFactory(nombre="Viejo")
    url = f"{URL_PROYECTOS}{proyecto.pk}/"
    put = cliente_editor.put(url, datos_proyecto(nombre="Nuevo"), format="json")
    assert put.status_code == 200
    patch = cliente_editor.patch(url, {"activo": False}, format="json")
    assert patch.status_code == 200
    proyecto.refresh_from_db()
    assert (proyecto.nombre, proyecto.activo) == ("Nuevo", False)


def test_editor_no_puede_borrar_pero_admin_si(cliente_editor, cliente, admin):
    proyecto = ProyectoFactory()
    url = f"{URL_PROYECTOS}{proyecto.pk}/"
    assert cliente_editor.delete(url).status_code == 403
    cliente.force_authenticate(admin)
    assert cliente.delete(url).status_code == 204
    assert not Proyecto.objects.filter(pk=proyecto.pk).exists()


def test_codigo_duplicado_en_el_mismo_proyecto_devuelve_400(cliente_editor):
    caso = CasoDePruebaFactory(codigo="TC-001")
    respuesta = cliente_editor.post(
        "/api/v1/casos/",
        {
            "proyecto": caso.proyecto_id,
            "codigo": "TC-001",
            "titulo": "Otro",
            "pasos": "1. Abrir",
            "resultado_esperado": "OK",
        },
        format="json",
    )
    assert respuesta.status_code == 400


def test_ejecucion_fallida_sin_observaciones_devuelve_400(cliente_editor):
    caso = CasoDePruebaFactory()
    respuesta = cliente_editor.post(
        "/api/v1/ejecuciones/",
        {"caso": caso.pk, "resultado": "fallido", "fecha_ejecucion": "2026-12-29"},
        format="json",
    )
    assert respuesta.status_code == 400
    assert "observaciones" in respuesta.data


def test_ejecucion_registra_al_usuario_que_la_creo(cliente_editor, editor):
    caso = CasoDePruebaFactory()
    respuesta = cliente_editor.post(
        "/api/v1/ejecuciones/",
        {"caso": caso.pk, "resultado": "aprobado", "fecha_ejecucion": "2026-12-29"},
        format="json",
    )
    assert respuesta.status_code == 201
    assert EjecucionPrueba.objects.get().ejecutado_por == editor


def test_defecto_con_ejecucion_de_otro_caso_devuelve_400(cliente_editor):
    ejecucion = EjecucionPruebaFactory()
    otro_caso = CasoDePruebaFactory()
    respuesta = cliente_editor.post(
        "/api/v1/defectos/",
        {
            "caso": otro_caso.pk,
            "ejecucion": ejecucion.pk,
            "titulo": "Error",
            "descripcion": "Detalle",
        },
        format="json",
    )
    assert respuesta.status_code == 400
    assert "ejecucion" in respuesta.data


def test_listado_de_defectos_y_busqueda(cliente_normal):
    DefectoFactory(titulo="Saldo incorrecto")
    DefectoFactory(titulo="Botón deshabilitado")
    respuesta = cliente_normal.get("/api/v1/defectos/?search=saldo")
    assert respuesta.status_code == 200
    assert [d["titulo"] for d in respuesta.data["results"]] == ["Saldo incorrecto"]


def test_listado_no_tiene_problema_de_n_mas_1(cliente_normal):
    def consultas():
        with CaptureQueriesContext(connection) as capturadas:
            assert cliente_normal.get(URL_PROYECTOS).status_code == 200
        return len(capturadas)

    ProyectoFactory.create_batch(2)
    con_dos = consultas()
    ProyectoFactory.create_batch(8)
    con_diez = consultas()
    assert con_diez == con_dos


def test_endpoint_reporte_responde_202_y_encola_la_tarea(
    cliente_normal, monkeypatch
):
    llamadas = []

    class TareaFalsa:
        id = "tarea-123"

    monkeypatch.setattr(
        "gestion.api_views.generar_reporte_proyecto.delay",
        lambda pk: llamadas.append(pk) or TareaFalsa(),
    )
    proyecto = ProyectoFactory()
    respuesta = cliente_normal.post(f"{URL_PROYECTOS}{proyecto.pk}/reporte/")
    assert respuesta.status_code == 202
    assert respuesta.data == {"task_id": "tarea-123", "estado": "en cola"}
    assert llamadas == [proyecto.pk]
