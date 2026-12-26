from django.urls import path
from . import views

urlpatterns = [
    path("chat/", views.page),
    path("chat/send/", views.send),
    path("chat/cart/", views.cart),
    path("chat/reset/", views.reset),
]