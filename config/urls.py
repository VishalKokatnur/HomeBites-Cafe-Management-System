from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("sales.urls")),
    path("menu/", include("menu.urls")),
    path("tables/", include("tables.urls")),
    path("orders/", include("orders.urls")),
    path("billing/", include("billing.urls")),
    # Customer QR pages (no login needed)
    path("m/", include("orders.customer_urls")),
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]