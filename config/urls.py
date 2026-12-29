"""Rutas del proyecto. Cada app define las suyas en su propio urls.py."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("django.contrib.auth.urls")),
    path("api/v1/", include("gestion.api_urls")),
    path("api-auth/", include("rest_framework.urls")),
    path("", include("gestion.urls")),
]
