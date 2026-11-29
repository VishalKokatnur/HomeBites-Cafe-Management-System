from django.urls import path
from . import views

app_name = "orders"
urlpatterns = [
    path("", views.board, name="board"),
    path("cards/", views.cards, name="cards"),
    path("<int:pk>/status/", views.update_status, name="status"),
]