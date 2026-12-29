from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    PermissionRequiredMixin,
)
from django.db.models import Count
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    UpdateView,
)

from .models import Proyecto


class ProyectoListView(LoginRequiredMixin, ListView):
    """Listado de proyectos. Requiere haber iniciado sesión."""

    model = Proyecto
    paginate_by = 10
    context_object_name = "proyectos"

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .select_related("responsable")
            .annotate(total_casos=Count("casos"))
            .order_by("nombre")
        )


class ProyectoDetailView(LoginRequiredMixin, DetailView):
    """Detalle de un proyecto con sus casos de prueba."""

    model = Proyecto
    context_object_name = "proyecto"

    def get_queryset(self):
        return super().get_queryset().select_related("responsable")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["casos"] = self.object.casos.all()
        return contexto


class ProyectoCreateView(
    LoginRequiredMixin, PermissionRequiredMixin, CreateView
):
    """Alta de proyectos. Requiere el permiso gestion.add_proyecto."""

    model = Proyecto
    fields = ["nombre", "descripcion", "responsable", "activo"]
    permission_required = "gestion.add_proyecto"
    success_url = reverse_lazy("gestion:proyecto_list")

    def form_valid(self, form):
        messages.success(self.request, "Proyecto creado correctamente.")
        return super().form_valid(form)


class ProyectoUpdateView(
    LoginRequiredMixin, PermissionRequiredMixin, UpdateView
):
    """Edición de proyectos. Requiere el permiso gestion.change_proyecto."""

    model = Proyecto
    fields = ["nombre", "descripcion", "responsable", "activo"]
    permission_required = "gestion.change_proyecto"

    def get_success_url(self):
        return reverse_lazy("gestion:proyecto_detail", args=[self.object.pk])

    def form_valid(self, form):
        messages.success(self.request, "Proyecto actualizado correctamente.")
        return super().form_valid(form)
