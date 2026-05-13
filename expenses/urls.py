from django.urls import path
from . import views

app_name = "expenses"

urlpatterns = [
    path("", views.expense_list, name="list"),
    path("create/", views.expense_create, name="create"),
    path("<int:pk>/edit/", views.expense_update, name="update"),
    path("<int:pk>/delete/", views.expense_delete, name="delete"),
    path("export/csv/", views.expense_export_csv, name="export_csv"),
    path("export/pdf/", views.expense_export_pdf, name="export_pdf"),
]
