"""
Django admin for screenshots app.
"""
from django.contrib import admin
from apps.screenshots.models import Screenshot


@admin.register(Screenshot)
class ScreenshotAdmin(admin.ModelAdmin):
	list_display = ['id', 'task', 'step_number', 'action_description', 'timestamp']
	list_filter = ['timestamp']
	readonly_fields = ['id', 'timestamp']
	search_fields = ['id', 'action_description']
	ordering = ['-timestamp']
	raw_id_fields = ['task']
