from django.urls import path
from . import views

urlpatterns = [
    path("chat/",           views.chat_message,      name="chat"),
    path("alerts/",         views.load_alerts,        name="load_alerts"),
    path("alerts/refresh/", views.refresh_alerts,     name="refresh_alerts"),
    path("chat/clear/",     views.clear_chat_history, name="clear_chat"),
]
