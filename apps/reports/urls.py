from django.urls import path

from . import views

urlpatterns = [
    path("daily/", views.daily_summary, name="daily_summary"),
    path("", views.report_list, name="report_list"),
    path("<slug:key>/", views.report_view, name="report_view"),
]
