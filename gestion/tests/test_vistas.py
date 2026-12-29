from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from gestion.models import Proyecto

User = get_user_model()


class RolesYVistasTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("crear_roles", verbosity=0)
        cls.proyecto = Proyecto.objects.create(nombre="Tienda online")
        cls.normal = User.objects.create_user("normal", password="x" * 12)
        cls.editor = User.objects.create_user("editor", password="x" * 12)
        cls.editor.groups.add(Group.objects.get(name="Editor"))

    def test_modelo_de_usuario_es_custom(self):
        self.assertEqual(User._meta.label, "users.CustomUser")

    def test_listado_exige_login(self):
        url = reverse("gestion:proyecto_list")
        respuesta = self.client.get(url)
        self.assertRedirects(respuesta, f"/cuentas/login/?next={url}")

    def test_listado_y_detalle_para_usuario_autenticado(self):
        self.client.force_login(self.normal)
        listado = self.client.get(reverse("gestion:proyecto_list"))
        self.assertContains(listado, "Tienda online")
        detalle = self.client.get(self.proyecto.get_absolute_url())
        self.assertEqual(detalle.status_code, 200)

    def test_usuario_normal_recibe_403_al_crear_y_editar(self):
        self.client.force_login(self.normal)
        crear = self.client.get(reverse("gestion:proyecto_create"))
        editar = self.client.get(
            reverse("gestion:proyecto_update", args=[self.proyecto.pk])
        )
        self.assertEqual(crear.status_code, 403)
        self.assertEqual(editar.status_code, 403)
        self.assertContains(crear, "403 - Acceso denegado", status_code=403)

    def test_editor_puede_crear_y_editar(self):
        self.client.force_login(self.editor)
        respuesta = self.client.post(
            reverse("gestion:proyecto_create"),
            {"nombre": "App móvil", "descripcion": "", "activo": "on"},
        )
        self.assertRedirects(respuesta, reverse("gestion:proyecto_list"))
        self.assertTrue(Proyecto.objects.filter(nombre="App móvil").exists())

        editar = self.client.post(
            reverse("gestion:proyecto_update", args=[self.proyecto.pk]),
            {"nombre": "Tienda v2", "descripcion": "", "activo": "on"},
        )
        self.assertRedirects(editar, self.proyecto.get_absolute_url())
        self.proyecto.refresh_from_db()
        self.assertEqual(self.proyecto.nombre, "Tienda v2")

    def test_editor_no_puede_borrar_en_admin(self):
        self.assertFalse(self.editor.has_perm("gestion.delete_proyecto"))

    def test_anonimo_en_vista_con_permiso_va_al_login(self):
        url = reverse("gestion:proyecto_create")
        self.assertRedirects(
            self.client.get(url), f"/cuentas/login/?next={url}"
        )

    def test_navbar_heredado_y_enlace_nuevo_solo_con_permiso(self):
        self.client.force_login(self.normal)
        html = self.client.get(reverse("gestion:proyecto_list")).content.decode()
        self.assertIn('class="navbar"', html)
        self.assertIn("css/estilos.css", html)
        self.assertNotIn("Nuevo proyecto", html)
        self.client.force_login(self.editor)
        html = self.client.get(reverse("gestion:proyecto_list")).content.decode()
        self.assertIn("Nuevo proyecto", html)

    def test_crear_roles_es_idempotente(self):
        call_command("crear_roles", verbosity=0)
        self.assertEqual(Group.objects.filter(name="Editor").count(), 1)
        self.assertEqual(Group.objects.get(name="Editor").permissions.count(), 12)
