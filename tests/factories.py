"""Fábricas de datos de prueba (factory_boy)."""
import datetime

import factory
from django.contrib.auth import get_user_model

from gestion.models import CasoDePrueba, Defecto, EjecucionPrueba, Proyecto

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    username = factory.Sequence(lambda n: f"usuario{n}")
    email = factory.LazyAttribute(lambda o: f"{o.username}@example.com")
    first_name = "Persona"
    last_name = factory.Sequence(lambda n: f"Prueba{n}")

    @factory.post_generation
    def password(self, create, extracted, **kwargs):
        self.set_password(extracted or "clave-de-prueba-123")
        if create:
            self.save()


class ProyectoFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Proyecto

    nombre = factory.Sequence(lambda n: f"Proyecto {n}")
    descripcion = "Proyecto generado para pruebas."
    responsable = factory.SubFactory(UserFactory)


class CasoDePruebaFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = CasoDePrueba

    proyecto = factory.SubFactory(ProyectoFactory)
    codigo = factory.Sequence(lambda n: f"TC-{n:03d}")
    titulo = factory.Sequence(lambda n: f"Caso de prueba {n}")
    pasos = "1. Abrir la app\n2. Completar el formulario"
    resultado_esperado = "El sistema responde correctamente"


class EjecucionPruebaFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = EjecucionPrueba

    caso = factory.SubFactory(CasoDePruebaFactory)
    resultado = EjecucionPrueba.Resultado.APROBADO
    fecha_ejecucion = factory.LazyFunction(datetime.date.today)


class DefectoFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Defecto

    caso = factory.SubFactory(CasoDePruebaFactory)
    titulo = factory.Sequence(lambda n: f"Defecto {n}")
    descripcion = "Pasos para reproducir y resultado obtenido."
