from django.urls import path

from . import views

urlpatterns = [
    path("", views.production_list, name="production_list"),
    path("new/", views.production_add, name="production_add"),
    path("<int:pk>/", views.production_edit, name="production_edit"),
    path("<int:pk>/void/", views.production_void, name="production_void"),
    path("downtime/", views.downtime_list, name="downtime_list"),
    path("downtime/new/", views.downtime_add, name="downtime_add"),
    path("downtime/<int:pk>/", views.downtime_edit, name="downtime_edit"),
    path("downtime/<int:pk>/void/", views.downtime_void, name="downtime_void"),
]
