"""
Django admin for sessions app.
"""
from django.contrib import admin
from apps.sessions.models import BrowserSession


@admin.register(BrowserSession)
class BrowserSessionAdmin(admin.ModelAdmin):
	list_display = ['id', 'is_active', 'gcp_logged_in', 'created_at', 'updated_at']
	list_filter = ['is_active', 'gcp_logged_in', 'created_at']
	readonly_fields = ['id', 'created_at', 'updated_at']
	search_fields = ['id']
	ordering = ['-created_at']
