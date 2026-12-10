from django.urls import path

from . import views

urlpatterns = [
    path("", views.order_list, name="order_list"),
    path("new/", views.order_add, name="order_add"),
    path("<int:pk>/", views.order_detail, name="order_detail"),
    path("<int:pk>/edit/", views.order_edit, name="order_edit"),
    path("<int:pk>/pay/", views.order_pay, name="order_pay"),
    path("<int:pk>/cancel/", views.order_cancel, name="order_cancel"),
    path("<int:pk>/deliver/", views.order_deliver, name="order_deliver"),
    path("payments/<int:pk>/void/", views.payment_void, name="payment_void"),
]
