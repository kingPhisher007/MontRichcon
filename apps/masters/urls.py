from django.urls import path

from . import views

urlpatterns = [
    path("<slug:key>/", views.master_list, name="master_list"),
    path("<slug:key>/new/", views.master_add, name="master_add"),
    path("<slug:key>/<int:pk>/", views.master_edit, name="master_edit"),
    path("<slug:key>/<int:pk>/active/", views.master_toggle, name="master_toggle"),
    path("<slug:key>/<int:pk>/destinations/add/", views.destination_add, name="destination_add"),
    path("<slug:key>/<int:pk>/destinations/<int:dest_pk>/remove/", views.destination_remove, name="destination_remove"),
]
