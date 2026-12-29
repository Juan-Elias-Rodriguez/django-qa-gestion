from django.contrib import admin, messages

from .models import (
    CasoDePrueba,
    Defecto,
    EjecucionPrueba,
    EventoAuditoria,
    Proyecto,
)


class CasoDePruebaInline(admin.TabularInline):
    model = CasoDePrueba
    extra = 0
    fields = ("codigo", "titulo", "prioridad", "estado")
    show_change_link = True


class EjecucionPruebaInline(admin.TabularInline):
    model = EjecucionPrueba
    extra = 0
    fields = ("fecha_ejecucion", "resultado", "ejecutado_por", "observaciones")
    autocomplete_fields = ("ejecutado_por",)


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "responsable", "activo", "total_casos", "created_at")
    list_filter = ("activo",)
    search_fields = ("nombre", "descripcion")
    list_editable = ("activo",)
    autocomplete_fields = ("responsable",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [CasoDePruebaInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("casos")

    @admin.display(description="casos")
    def total_casos(self, obj):
        return len(obj.casos.all())


@admin.register(CasoDePrueba)
class CasoDePruebaAdmin(admin.ModelAdmin):
    list_display = ("codigo", "titulo", "proyecto", "prioridad", "estado")
    list_filter = ("estado", "prioridad", "proyecto")
    search_fields = ("codigo", "titulo", "pasos")
    list_editable = ("prioridad",)
    list_select_related = ("proyecto",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [EjecucionPruebaInline]
    actions = ["marcar_listo", "marcar_obsoleto"]

    @admin.action(description="Marcar casos seleccionados como listos")
    def marcar_listo(self, request, queryset):
        actualizados = queryset.exclude(
            estado=CasoDePrueba.Estado.LISTO
        ).update(estado=CasoDePrueba.Estado.LISTO)
        self.message_user(
            request,
            f"{actualizados} caso(s) marcado(s) como listos.",
            messages.SUCCESS,
        )

    @admin.action(description="Marcar casos seleccionados como obsoletos")
    def marcar_obsoleto(self, request, queryset):
        actualizados = queryset.exclude(
            estado=CasoDePrueba.Estado.OBSOLETO
        ).update(estado=CasoDePrueba.Estado.OBSOLETO)
        self.message_user(
            request,
            f"{actualizados} caso(s) marcado(s) como obsoletos.",
            messages.SUCCESS,
        )


@admin.register(EjecucionPrueba)
class EjecucionPruebaAdmin(admin.ModelAdmin):
    list_display = ("caso", "resultado", "fecha_ejecucion", "ejecutado_por")
    list_filter = ("resultado", "fecha_ejecucion")
    search_fields = ("caso__codigo", "caso__titulo", "observaciones")
    list_select_related = ("caso", "ejecutado_por")
    autocomplete_fields = ("ejecutado_por",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Defecto)
class DefectoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "caso", "severidad", "estado", "created_at")
    list_filter = ("severidad", "estado")
    search_fields = ("titulo", "descripcion", "caso__codigo")
    list_editable = ("estado",)
    list_select_related = ("caso",)
    readonly_fields = ("created_at", "updated_at")
    actions = ["marcar_resuelto"]

    @admin.action(description="Marcar defectos seleccionados como resueltos")
    def marcar_resuelto(self, request, queryset):
        actualizados = queryset.filter(
            estado=Defecto.Estado.ABIERTO
        ).update(estado=Defecto.Estado.RESUELTO)
        self.message_user(
            request,
            f"{actualizados} defecto(s) marcado(s) como resueltos.",
            messages.SUCCESS,
        )


@admin.register(EventoAuditoria)
class EventoAuditoriaAdmin(admin.ModelAdmin):
    """Solo lectura: la auditoría no se edita a mano."""

    list_display = ("created_at", "modelo", "objeto_id", "descripcion")
    list_filter = ("modelo",)
    search_fields = ("descripcion",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
