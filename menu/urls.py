from django.urls import path
from . import views

app_name = "menu"
urlpatterns = [
    path("", views.item_list, name="list"),
    path("add/", views.item_add, name="add"),
    path("<int:pk>/edit/", views.item_edit, name="edit"),
    path("<int:pk>/toggle/", views.item_toggle, name="toggle"),
    path("<int:pk>/delete/", views.item_delete, name="delete"),
    path("categories/", views.category_list, name="categories"),
    path("categories/add/", views.category_add, name="category_add"),
    path("categories/<int:pk>/edit/", views.category_edit, name="category_edit"),
]