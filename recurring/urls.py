from django.urls import path
from . import views

urlpatterns = [
    path("",                      views.recurring_list,    name="list"),
    path("crear/",                views.recurring_create,  name="create"),
    path("<int:pk>/editar/",      views.recurring_edit,    name="edit"),
    path("<int:pk>/eliminar/",    views.recurring_delete,  name="delete"),
    path("<int:pk>/ejecutar/",    views.recurring_run_now, name="run_now"),
]
