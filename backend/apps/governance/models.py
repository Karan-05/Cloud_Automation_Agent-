"\"\"\"Models for governance: audit logging, secrets, comments.\"\"\""
from django.db import models
from django.utils import timezone


class AuditLog(models.Model):
	"""
	Immutable audit record for important platform events.
	"""
	session = models.ForeignKey(
		'browser_sessions.BrowserSession',
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='audit_logs',
	)
	task = models.ForeignKey(
		'tasks.Task',
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='audit_logs',
	)
	event_type = models.CharField(max_length=100)
	actor_role = models.CharField(max_length=50, default='unknown')
	message = models.CharField(max_length=500)
	metadata = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(default=timezone.now)

	class Meta:
		db_table = 'audit_logs'
		ordering = ['-created_at']

	def __str__(self):
		return f'{self.event_type} ({self.actor_role})'


class Secret(models.Model):
	"""
	Secure storage for named secrets so that redaction can occur consistently.
	"""
	name = models.CharField(max_length=100, unique=True)
	value = models.CharField(max_length=500)
	redaction_hint = models.CharField(max_length=50, default='***')
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = 'secrets'
		ordering = ['name']

	def __str__(self):
		return self.name
