from django.urls import path

from . import views

urlpatterns = [
    path("", views.receipt_list, name="receipt_list"),
    path("<int:pk>/", views.receipt_detail, name="receipt_detail"),
    path("<int:pk>/print/", views.receipt_print, name="receipt_print"),
    path("notes/<int:pk>/print/", views.note_print, name="note_print"),
]
