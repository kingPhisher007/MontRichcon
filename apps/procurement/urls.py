from django.urls import path

from . import views

urlpatterns = [
    path("", views.purchase_list, name="purchase_list"),
    path("new/", views.purchase_add, name="purchase_add"),
    path("<int:pk>/", views.purchase_edit, name="purchase_edit"),
    path("<int:pk>/void/", views.purchase_void, name="purchase_void"),
]
