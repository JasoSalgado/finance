from django.urls import path
from . import views

urlpatterns = [
    path("", views.btc_list, name="list"),
    path("new/", views.btc_create, name="create"),
    path("update-price/", views.btc_price_update, name="update_price"),
    path("<int:pk>/delete/", views.btc_delete, name="delete"),
    path("export/options/", views.btc_export_options, name="export_options"),
    path("export/csv/", views.btc_export_csv, name="export_csv"),
    path("export/pdf/", views.btc_export_pdf, name="export_pdf"),
]
