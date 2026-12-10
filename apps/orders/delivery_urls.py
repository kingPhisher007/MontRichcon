from django.urls import path

from . import views

urlpatterns = [
    path("", views.delivery_list, name="delivery_list"),
    path("new/", views.delivery_pick, name="delivery_pick"),
    path("<int:pk>/", views.delivery_detail, name="delivery_detail"),
    path("<int:pk>/void/", views.delivery_void, name="delivery_void"),
]
