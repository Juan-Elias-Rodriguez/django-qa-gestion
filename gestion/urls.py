from django.urls import path

from . import views

app_name = "gestion"

urlpatterns = [
    path("", views.ProyectoListView.as_view(), name="proyecto_list"),
    path(
        "proyectos/nuevo/",
        views.ProyectoCreateView.as_view(),
        name="proyecto_create",
    ),
    path(
        "proyectos/<int:pk>/",
        views.ProyectoDetailView.as_view(),
        name="proyecto_detail",
    ),
    path(
        "proyectos/<int:pk>/editar/",
        views.ProyectoUpdateView.as_view(),
        name="proyecto_update",
    ),
]
