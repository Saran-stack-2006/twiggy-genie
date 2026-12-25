from django.urls import path
from . import api

urlpatterns = [
    path("restaurants", api.restaurants),
    path("restaurants/<str:restaurant_id>/menu", api.menu),
    path("cart", api.cart),
    path("cart/items", api.cart_items),
    path("orders/preview", api.preview),
    path("orders", api.orders),
    path("orders/<int:order_id>", api.order_detail),
    path("orders/<int:order_id>/cancel", api.order_cancel),
]