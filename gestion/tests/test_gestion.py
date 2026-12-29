from datetime import date

from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from gestion.models import (
    CasoDePrueba,
    Defecto,
    EjecucionPrueba,
    EventoAuditoria,
    Proyecto,
)

User = get_user_model()


def crear_caso(proyecto, codigo="TC-001"):
    return CasoDePrueba.objects.create(
        proyecto=proyecto,
        codigo=codigo,
        titulo="Login con credenciales válidas",
        pasos="1. Abrir login\n2. Ingresar datos",
        resultado_esperado="Ingresa al panel",
    )


class ModelosTests(TestCase):
    def setUp(self):
        self.proyecto = Proyecto.objects.create(nombre="Tienda online")

    def test_timestamps_automaticos(self):
        self.assertIsNotNone(self.proyecto.created_at)
        anterior = self.proyecto.updated_at
        self.proyecto.descripcion = "Cambio"
        self.proyecto.save()
        self.proyecto.refresh_from_db()
        self.assertGreaterEqual(self.proyecto.updated_at, anterior)

    def test_codigo_unico_por_proyecto(self):
        crear_caso(self.proyecto)
        otro = Proyecto.objects.create(nombre="App móvil")
        crear_caso(otro)  # mismo código en otro proyecto: permitido
        with self.assertRaises(Exception):
            crear_caso(self.proyecto)

    def test_ejecucion_fallida_exige_observaciones(self):
        caso = crear_caso(self.proyecto)
        ejecucion = EjecucionPrueba(
            caso=caso,
            resultado=EjecucionPrueba.Resultado.FALLIDO,
            fecha_ejecucion=date(2026, 12, 29),
        )
        with self.assertRaises(ValidationError):
            ejecucion.full_clean()
        ejecucion.observaciones = "El botón no responde"
        ejecucion.full_clean()

    def test_defecto_con_ejecucion_de_otro_caso_es_invalido(self):
        caso_a = crear_caso(self.proyecto, "TC-001")
        caso_b = crear_caso(self.proyecto, "TC-002")
        ejecucion = EjecucionPrueba.objects.create(
            caso=caso_a,
            resultado=EjecucionPrueba.Resultado.APROBADO,
            fecha_ejecucion=date(2026, 12, 29),
        )
        defecto = Defecto(
            caso=caso_b,
            ejecucion=ejecucion,
            titulo="Error",
            descripcion="Detalle",
        )
        with self.assertRaises(ValidationError):
            defecto.full_clean()

    def test_borrar_proyecto_borra_casos_pero_borrar_usuario_no(self):
        usuario = User.objects.create_user("qa1", password="x" * 12)
        self.proyecto.responsable = usuario
        self.proyecto.save()
        crear_caso(self.proyecto)
        usuario.delete()
        self.proyecto.refresh_from_db()
        self.assertIsNone(self.proyecto.responsable)
        self.proyecto.delete()
        self.assertEqual(CasoDePrueba.objects.count(), 0)


class SenalesTests(TestCase):
    def test_creacion_genera_evento_de_auditoria(self):
        proyecto = Proyecto.objects.create(nombre="Banco")
        caso = crear_caso(proyecto)
        defecto = Defecto.objects.create(
            caso=caso,
            titulo="Saldo incorrecto",
            descripcion="Detalle",
            severidad=Defecto.Severidad.CRITICA,
        )
        eventos = EventoAuditoria.objects.filter(modelo="Defecto")
        self.assertEqual(eventos.count(), 1)
        self.assertEqual(eventos[0].objeto_id, defecto.pk)
        self.assertIn("severidad crítica", eventos[0].descripcion)

    def test_modificar_no_duplica_eventos_y_no_se_audita_a_si_mismo(self):
        proyecto = Proyecto.objects.create(nombre="Banco")
        proyecto.descripcion = "Nueva"
        proyecto.save()
        self.assertEqual(
            EventoAuditoria.objects.filter(modelo="Proyecto").count(), 1
        )
        self.assertFalse(
            EventoAuditoria.objects.filter(modelo="EventoAuditoria").exists()
        )

    def test_log_en_consola(self):
        with self.assertLogs("gestion.auditoria", level="INFO") as cm:
            Proyecto.objects.create(nombre="Logs")
        self.assertIn("Proyecto", cm.output[0])


class AdminTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            "admin", "a@example.com", "x" * 12
        )
        self.client.force_login(self.admin_user)
        self.proyecto = Proyecto.objects.create(nombre="Tienda")

    def test_modelos_registrados(self):
        for modelo in (Proyecto, CasoDePrueba, EjecucionPrueba, Defecto):
            self.assertIn(modelo, site._registry)

    def test_inlines_configurados(self):
        self.assertTrue(site._registry[Proyecto].inlines)
        self.assertTrue(site._registry[CasoDePrueba].inlines)

    def test_listados_cargan(self):
        crear_caso(self.proyecto)
        for url in (
            "proyecto",
            "casodeprueba",
            "ejecucionprueba",
            "defecto",
            "eventoauditoria",
        ):
            respuesta = self.client.get(f"/admin/gestion/{url}/")
            self.assertEqual(respuesta.status_code, 200, url)

    def test_pantalla_de_proyecto_con_inline(self):
        crear_caso(self.proyecto)
        respuesta = self.client.get(
            f"/admin/gestion/proyecto/{self.proyecto.pk}/change/"
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "TC-001")

    def test_action_marcar_listo(self):
        caso = crear_caso(self.proyecto)
        self.client.post(
            "/admin/gestion/casodeprueba/",
            {"action": "marcar_listo", "_selected_action": [caso.pk]},
        )
        caso.refresh_from_db()
        self.assertEqual(caso.estado, CasoDePrueba.Estado.LISTO)

    def test_action_marcar_resuelto(self):
        caso = crear_caso(self.proyecto)
        defecto = Defecto.objects.create(
            caso=caso, titulo="Bug", descripcion="Detalle"
        )
        self.client.post(
            "/admin/gestion/defecto/",
            {"action": "marcar_resuelto", "_selected_action": [defecto.pk]},
        )
        defecto.refresh_from_db()
        self.assertEqual(defecto.estado, Defecto.Estado.RESUELTO)
