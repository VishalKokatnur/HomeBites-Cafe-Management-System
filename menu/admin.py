from django.contrib import admin
from .models import Category, MenuItem

admin.site.register(Category)


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_available", "is_active")
    list_filter = ("category", "is_available", "is_active")