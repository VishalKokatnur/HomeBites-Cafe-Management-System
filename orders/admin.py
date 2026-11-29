from django.contrib import admin
from .models import CafeSetting, Order, OrderItem, Payment


class ItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "table", "source", "status", "total_amount", "created_at")
    list_filter = ("status", "source")
    inlines = [ItemInline]


admin.site.register(Payment)
admin.site.register(CafeSetting)