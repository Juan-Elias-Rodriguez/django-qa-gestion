from rest_framework import serializers

from .models import CasoDePrueba, Defecto, EjecucionPrueba, Proyecto


class ProyectoSerializer(serializers.ModelSerializer):
    responsable_nombre = serializers.StringRelatedField(
        source="responsable", read_only=True
    )
    total_casos = serializers.SerializerMethodField()

    class Meta:
        model = Proyecto
        fields = [
            "id",
            "nombre",
            "descripcion",
            "activo",
            "responsable",
            "responsable_nombre",
            "total_casos",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_total_casos(self, obj):
        # El ViewSet anota total_casos; si no está, se cuenta (alta/edición).
        if hasattr(obj, "total_casos"):
            return obj.total_casos
        return obj.casos.count()


class CasoDePruebaSerializer(serializers.ModelSerializer):
    proyecto_nombre = serializers.CharField(
        source="proyecto.nombre", read_only=True
    )

    class Meta:
        model = CasoDePrueba
        fields = [
            "id",
            "proyecto",
            "proyecto_nombre",
            "codigo",
            "titulo",
            "precondiciones",
            "pasos",
            "resultado_esperado",
            "prioridad",
            "estado",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class EjecucionPruebaSerializer(serializers.ModelSerializer):
    caso_codigo = serializers.CharField(source="caso.codigo", read_only=True)

    class Meta:
        model = EjecucionPrueba
        fields = [
            "id",
            "caso",
            "caso_codigo",
            "ejecutado_por",
            "resultado",
            "fecha_ejecucion",
            "observaciones",
            "created_at",
        ]
        read_only_fields = ["ejecutado_por", "created_at"]

    def validate(self, attrs):
        resultado = attrs.get("resultado", getattr(self.instance, "resultado", None))
        observaciones = attrs.get(
            "observaciones", getattr(self.instance, "observaciones", "")
        )
        necesita_detalle = resultado in (
            EjecucionPrueba.Resultado.FALLIDO,
            EjecucionPrueba.Resultado.BLOQUEADO,
        )
        if necesita_detalle and not (observaciones or "").strip():
            raise serializers.ValidationError(
                {
                    "observaciones": (
                        "Si la ejecución falla o queda bloqueada, "
                        "describí qué ocurrió."
                    )
                }
            )
        return attrs


class DefectoSerializer(serializers.ModelSerializer):
    caso_codigo = serializers.CharField(source="caso.codigo", read_only=True)

    class Meta:
        model = Defecto
        fields = [
            "id",
            "caso",
            "caso_codigo",
            "ejecucion",
            "titulo",
            "descripcion",
            "severidad",
            "estado",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def validate(self, attrs):
        caso = attrs.get("caso", getattr(self.instance, "caso", None))
        ejecucion = attrs.get("ejecucion", getattr(self.instance, "ejecucion", None))
        if ejecucion is not None and caso is not None:
            if ejecucion.caso_id != caso.pk:
                raise serializers.ValidationError(
                    {
                        "ejecucion": (
                            "La ejecución elegida pertenece a otro "
                            "caso de prueba."
                        )
                    }
                )
        return attrs
