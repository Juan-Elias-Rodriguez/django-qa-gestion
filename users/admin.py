from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = (
        "username",
        "email",
        "cargo",
        "is_staff",
        "is_active",
    )
    list_filter = UserAdmin.list_filter + ("cargo",)
    search_fields = ("username", "first_name", "last_name", "email", "cargo")
    fieldsets = UserAdmin.fieldsets + (
        ("Perfil", {"fields": ("cargo", "telefono")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Perfil", {"fields": ("cargo", "telefono")}),
    )
