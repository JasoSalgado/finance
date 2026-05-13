from django.urls import path
from . import views

urlpatterns = [
    path("",             views.budget_list,   name="list"),
    path("crear/",       views.budget_create, name="create"),
    path("<int:pk>/editar/",  views.budget_edit,   name="edit"),
    path("<int:pk>/eliminar/", views.budget_delete, name="delete"),
]
