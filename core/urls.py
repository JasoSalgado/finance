from django.urls import path
from . import views

urlpatterns = [
    path("import-csv/",   views.import_csv,        name="import_csv"),
    path("export-xlsx/",  views.export_xlsx,        name="export_xlsx"),
    path("analytics/",    views.admin_analytics,    name="admin_analytics"),
    path("analytics/api/",views.analytics_api,      name="analytics_api"),
]
