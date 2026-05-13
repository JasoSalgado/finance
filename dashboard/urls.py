from django.urls import path
from . import views

urlpatterns = [
    path("", views.overview, name="overview"),
    path("export/pdf/", views.dashboard_export_pdf, name="export_pdf"),
    path("export/csv/", views.dashboard_export_csv, name="export_csv"),
]
