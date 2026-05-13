from django.contrib import admin

from .models import SystemLog


@admin.register(SystemLog)
class SystemLogAdmin(admin.ModelAdmin):
	list_display = ("created_at", "level", "action", "user")
	list_filter = ("level", "action", "created_at")
	search_fields = ("action", "description", "user__username")
	readonly_fields = ("created_at",)
	ordering = ("-created_at",)

	def has_add_permission(self, request):
		return False

	def has_change_permission(self, request, obj=None):
		return False
