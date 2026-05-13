from django.urls import path
from . import views

app_name = "income"

urlpatterns = [
    path("", views.income_list, name="list"),
    path("create/", views.income_create, name="create"),
    path("<int:pk>/edit/", views.income_update, name="update"),
    path("<int:pk>/delete/", views.income_delete, name="delete"),
    path("export/csv/", views.income_export_csv, name="export_csv"),
    path("export/pdf/", views.income_export_pdf, name="export_pdf"),
]
