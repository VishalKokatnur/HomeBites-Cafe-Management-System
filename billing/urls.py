from django.urls import path
from . import views

app_name = "billing"
urlpatterns = [
    path("", views.pos, name="pos"),
    path("create/", views.pos_create, name="pos_create"),
    path("open/", views.open_bills, name="open"),
    path("history/", views.history, name="history"),
    path("bill/<int:pk>/", views.bill, name="bill"),
    path("bill/<int:pk>/pay/", views.pay, name="pay"),
    path("bill/<int:pk>/pdf/", views.bill_pdf, name="pdf"),
    path("bill/<int:pk>/upi-qr.png", views.upi_qr, name="upi_qr"),
    path("settings/", views.settings_page, name="settings"),
]