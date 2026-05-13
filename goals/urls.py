from django.urls import path
from . import views

urlpatterns = [
    path("", views.goal_list, name="list"),
    path("new/", views.goal_create, name="create"),
    path("<int:pk>/contribute/", views.goal_contribute, name="contribute"),
    path("<int:pk>/edit/", views.goal_edit, name="edit"),
    path("<int:pk>/delete/", views.goal_delete, name="delete"),
    path("<int:pk>/aportaciones/", views.goal_contributions_list, name="contributions"),
    path("<int:pk>/aportaciones/pdf/", views.goal_contributions_pdf, name="contributions_pdf"),
]
