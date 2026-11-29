from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CafeUserAdmin(UserAdmin):
    list_display = ("username", "role", "is_active")
    fieldsets = UserAdmin.fieldsets + (("Café role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Café role", {"fields": ("role",)}),)