from rest_framework.routers import DefaultRouter

from . import api_views

router = DefaultRouter()
router.register("proyectos", api_views.ProyectoViewSet, basename="proyecto")
router.register("casos", api_views.CasoDePruebaViewSet, basename="caso")
router.register(
    "ejecuciones", api_views.EjecucionPruebaViewSet, basename="ejecucion"
)
router.register("defectos", api_views.DefectoViewSet, basename="defecto")

urlpatterns = router.urls
