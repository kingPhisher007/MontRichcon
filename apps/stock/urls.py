from django.urls import path

from . import views

urlpatterns = [
    path("", views.stock_overview, name="stock_overview"),
    path("history/", views.stock_history, name="stock_history"),
    path("adjust/", views.stock_adjust, name="stock_adjust"),
]
