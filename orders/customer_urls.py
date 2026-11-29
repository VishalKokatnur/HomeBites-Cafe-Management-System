# from django.urls import path
# from . import customer_views as v

# app_name = "customer"
# urlpatterns = [
#     path("<str:token>/", v.menu_page, name="menu"),
#     path("<str:token>/order/", v.place_order, name="place_order"),
#     path("<str:token>/order/<int:pk>/", v.confirm, name="confirm"),
#     path("<str:token>/order/<int:pk>/status/", v.order_status, name="order_status"),
# ]

from django.urls import path
from . import customer_views as v

app_name = "customer"
urlpatterns = [
    path("<str:token>/", v.menu_page, name="menu"),
    path("<str:token>/order/", v.place_order, name="place_order"),
    path("<str:token>/order/<int:pk>/", v.confirm, name="confirm"),
    path("<str:token>/order/<int:pk>/status/", v.order_status, name="order_status"),
    path("<str:token>/order/<int:pk>/pay-qr.png", v.pay_qr, name="pay_qr"),
]