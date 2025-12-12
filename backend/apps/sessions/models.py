"""
Session models for browser session and cookie management.
"""
import uuid
from django.db import models


ROLE_CHOICES = [
	('admin', 'Admin'),
	('analyst', 'Analyst'),
	('mlops', 'MLOps'),
	('devops', 'DevOps'),
	('bo', 'Business Owner'),
]


class BrowserSession(models.Model):
	ROLE_CHOICES = ROLE_CHOICES
	"""
	Represents a browser automation session.
	Only one active session at a time.
	"""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)
	is_active = models.BooleanField(default=True)
	gcp_logged_in = models.BooleanField(default=False)
	user_name = models.CharField(max_length=100, default='demo')
	user_role = models.CharField(max_length=32, choices=ROLE_CHOICES, default='analyst')
	cookies_path = models.CharField(max_length=500, blank=True, null=True)
	profile_path = models.CharField(max_length=500, blank=True, null=True)
	last_url = models.URLField(max_length=2000, blank=True, null=True)
	permission_grants = models.JSONField(default=dict, blank=True)

	class Meta:
		db_table = 'browser_sessions'
		ordering = ['-created_at']
		indexes = [
			models.Index(fields=['is_active']),
			models.Index(fields=['created_at']),
		]

	def __str__(self):
		return f"Session {self.id} ({'active' if self.is_active else 'inactive'})"

	@classmethod
	def get_active_session(cls):
		"""Get the currently active session, if any."""
		return cls.objects.filter(is_active=True).first()

	def deactivate(self):
		"""Mark this session as inactive."""
		self.is_active = False
		self.save()
