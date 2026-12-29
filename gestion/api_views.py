from django.db.models import Count
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import CasoDePrueba, Defecto, EjecucionPrueba, Proyecto
from .serializers import (
    CasoDePruebaSerializer,
    DefectoSerializer,
    EjecucionPruebaSerializer,
    ProyectoSerializer,
)
from .tasks import generar_reporte_proyecto


class ProyectoViewSet(viewsets.ModelViewSet):
    """CRUD de proyectos. Escritura según los permisos del modelo."""

    queryset = (
        Proyecto.objects.select_related("responsable")
        .annotate(total_casos=Count("casos"))
        .order_by("nombre")
    )
    serializer_class = ProyectoSerializer
    search_fields = ["nombre", "descripcion"]
    ordering_fields = ["nombre", "created_at"]

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated],
    )
    def reporte(self, request, pk=None):
        """Encola la generación del reporte y responde sin esperar."""
        proyecto = self.get_object()
        tarea = generar_reporte_proyecto.delay(proyecto.pk)
        return Response(
            {"task_id": tarea.id, "estado": "en cola"},
            status=status.HTTP_202_ACCEPTED,
        )


class CasoDePruebaViewSet(viewsets.ModelViewSet):
    queryset = CasoDePrueba.objects.select_related("proyecto").order_by(
        "proyecto__nombre", "codigo"
    )
    serializer_class = CasoDePruebaSerializer
    search_fields = ["codigo", "titulo"]
    ordering_fields = ["codigo", "prioridad", "estado"]


class EjecucionPruebaViewSet(viewsets.ModelViewSet):
    queryset = EjecucionPrueba.objects.select_related(
        "caso", "ejecutado_por"
    ).order_by("-fecha_ejecucion", "-id")
    serializer_class = EjecucionPruebaSerializer
    search_fields = ["caso__codigo", "observaciones"]
    ordering_fields = ["fecha_ejecucion", "resultado"]

    def perform_create(self, serializer):
        # Quien hace la petición queda registrado como ejecutor.
        serializer.save(ejecutado_por=self.request.user)


class DefectoViewSet(viewsets.ModelViewSet):
    queryset = Defecto.objects.select_related("caso", "ejecucion").order_by(
        "-created_at", "-id"
    )
    serializer_class = DefectoSerializer
    search_fields = ["titulo", "descripcion", "caso__codigo"]
    ordering_fields = ["created_at", "severidad", "estado"]
