from django.conf import settings
from django.db import models


class PageView(models.Model):
    """
    Registra cada visita de un usuario autenticado a una vista.
    El middleware PageViewMiddleware lo llena automaticamente.
    """
    user        = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="page_views",
    )
    path        = models.CharField(max_length=500)
    view_name   = models.CharField(max_length=200, blank=True)
    method      = models.CharField(max_length=10, default="GET")
    status_code = models.PositiveSmallIntegerField(default=200)
    duration_ms = models.PositiveIntegerField(default=0)
    session_key = models.CharField(max_length=40, blank=True)
    ip_address  = models.GenericIPAddressField(null=True, blank=True)
    user_agent  = models.CharField(max_length=300, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering  = ["-created_at"]
        indexes   = [
            models.Index(fields=["user", "created_at"]),
            models.Index(fields=["view_name", "created_at"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self):
        who = self.user.username if self.user else "anon"
        return f"{who} to {self.path} ({self.duration_ms}ms)"


class SystemLog(models.Model):
	"""Registro simple de acciones del sistema para auditoría y debugging.

	Se utiliza desde `core.utils.log_user_action` para guardar acciones
	del usuario de forma no crítica.
	"""
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		null=True,
		blank=True,
		on_delete=models.SET_NULL,
		related_name="system_logs",
	)
	level = models.CharField(max_length=20)
	action = models.CharField(max_length=100)
	description = models.TextField(blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-created_at"]

	def __str__(self) -> str:
		return f"{self.created_at.isoformat()} - {self.level} - {self.action}"
