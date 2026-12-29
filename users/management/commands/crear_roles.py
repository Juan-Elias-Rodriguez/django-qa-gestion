from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

from gestion.models import (
    CasoDePrueba,
    Defecto,
    EjecucionPrueba,
    Proyecto,
)

ROLES = {
    "Editor": {
        Proyecto: ("view", "add", "change"),
        CasoDePrueba: ("view", "add", "change"),
        EjecucionPrueba: ("view", "add", "change"),
        Defecto: ("view", "add", "change"),
    },
}


class Command(BaseCommand):
    help = "Crea los grupos (roles) del sistema con sus permisos. Es idempotente."

    def handle(self, *args, **options):
        from django.contrib.contenttypes.models import ContentType

        for nombre, modelos in ROLES.items():
            grupo, creado = Group.objects.get_or_create(name=nombre)
            permisos = []
            for modelo, acciones in modelos.items():
                tipo = ContentType.objects.get_for_model(modelo)
                codenames = [f"{a}_{modelo._meta.model_name}" for a in acciones]
                permisos += list(
                    Permission.objects.filter(
                        content_type=tipo, codename__in=codenames
                    )
                )
            grupo.permissions.set(permisos)
            estado = "creado" if creado else "actualizado"
            self.stdout.write(
                self.style.SUCCESS(
                    f"Grupo '{nombre}' {estado} con {len(permisos)} permisos."
                )
            )
