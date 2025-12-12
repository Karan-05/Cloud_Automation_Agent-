"""
Django admin for tasks app.
"""
from django.contrib import admin
from apps.tasks.models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
	list_display = ['id', 'command_preview', 'status', 'session', 'created_at', 'completed_at']
	list_filter = ['status', 'created_at']
	readonly_fields = ['id', 'created_at', 'started_at', 'completed_at']
	search_fields = ['command', 'id']
	ordering = ['-created_at']
	raw_id_fields = ['session']

	def command_preview(self, obj):
		"""Show first 100 chars of command."""
		return obj.command[:100] + '...' if len(obj.command) > 100 else obj.command
	command_preview.short_description = 'Command'
