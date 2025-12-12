from django.contrib import admin
from apps.governance.models import AuditLog, Secret


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
	list_display = ('event_type', 'actor_role', 'session', 'task', 'created_at')
	search_fields = ('event_type', 'actor_role', 'message')
	list_filter = ('event_type', 'actor_role')


@admin.register(Secret)
class SecretAdmin(admin.ModelAdmin):
	list_display = ('name', 'redaction_hint', 'created_at')
	search_fields = ('name',)
