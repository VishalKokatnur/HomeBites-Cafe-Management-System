from django.urls import path
from . import views

app_name = "tables"
urlpatterns = [
    path("", views.table_list, name="list"),
    path("add/", views.table_add, name="add"),
    path("<int:pk>/edit/", views.table_edit, name="edit"),
    path("<int:pk>/toggle/", views.table_toggle, name="toggle"),
    path("<int:pk>/qr.png", views.qr_png, name="qr"),
]