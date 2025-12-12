"""
Screenshot models for managing browser screenshots.
"""
import uuid
from django.db import models
from apps.tasks.models import Task


class Screenshot(models.Model):
	"""
	Screenshot metadata and file references.
	"""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	task = models.ForeignKey(
		Task,
		on_delete=models.CASCADE,
		related_name='screenshots'
	)
	step_number = models.IntegerField(help_text='Action step number')
	file_path = models.CharField(max_length=500, help_text='Path to screenshot file')
	action_description = models.CharField(max_length=500, help_text='What action triggered this screenshot')
	url_at_capture = models.URLField(max_length=2000, help_text='Browser URL when captured')
	timestamp = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = 'screenshots'
		ordering = ['task', 'step_number']
		indexes = [
			models.Index(fields=['task', 'step_number']),
			models.Index(fields=['timestamp']),
		]

	def __str__(self):
		return f"Screenshot {self.id[:8]} - Step {self.step_number}"
