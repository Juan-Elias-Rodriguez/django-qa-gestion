import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from rest_framework.test import APIClient

from tests.factories import UserFactory


@pytest.fixture
def roles(db):
    """Crea el grupo Editor con sus permisos."""
    call_command("crear_roles", verbosity=0)


@pytest.fixture
def cliente():
    return APIClient()


@pytest.fixture
def usuario_normal(db):
    return UserFactory()


@pytest.fixture
def editor(roles):
    usuario = UserFactory()
    usuario.groups.add(Group.objects.get(name="Editor"))
    return usuario


@pytest.fixture
def admin(db):
    return UserFactory(is_staff=True, is_superuser=True)


@pytest.fixture
def cliente_editor(cliente, editor):
    cliente.force_authenticate(editor)
    return cliente


@pytest.fixture
def cliente_normal(cliente, usuario_normal):
    cliente.force_authenticate(usuario_normal)
    return cliente
