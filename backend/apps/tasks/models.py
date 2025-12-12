"""
Task models for automation task management.
"""
import uuid
from django.db import models
from apps.sessions.models import BrowserSession


class Task(models.Model):
	"""
	Represents a single automation task/command.
	"""
	STATUS_PENDING = 'pending'
	STATUS_APPROVAL_REQUIRED = 'approval_required'
	STATUS_APPROVED = 'approved'
	STATUS_RUNNING = 'running'
	STATUS_PAUSED = 'paused'
	STATUS_COMPLETED = 'completed'
	STATUS_FAILED = 'failed'
	STATUS_CANCELLED = 'cancelled'

	STATUS_CHOICES = [
		(STATUS_PENDING, 'Pending'),
		(STATUS_APPROVAL_REQUIRED, 'Approval required'),
		(STATUS_APPROVED, 'Approved'),
		(STATUS_RUNNING, 'Running'),
		(STATUS_PAUSED, 'Paused'),
		(STATUS_COMPLETED, 'Completed'),
		(STATUS_FAILED, 'Failed'),
		(STATUS_CANCELLED, 'Cancelled'),
	]

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	session = models.ForeignKey(
		BrowserSession,
		on_delete=models.CASCADE,
		related_name='tasks'
	)
	command = models.TextField(help_text='Natural language command from user')
	plan_steps = models.JSONField(default=list, blank=True)
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
	created_at = models.DateTimeField(auto_now_add=True)
	started_at = models.DateTimeField(null=True, blank=True)
	completed_at = models.DateTimeField(null=True, blank=True)
	error_message = models.TextField(blank=True, null=True)
	result_summary = models.TextField(blank=True, null=True)
	result_payload = models.JSONField(default=dict, blank=True)
	is_dry_run = models.BooleanField(default=False)
	requires_approval = models.BooleanField(default=False)
	approved = models.BooleanField(default=False)
	created_by_role = models.CharField(max_length=32, default='analyst')
	business_summary = models.TextField(blank=True, null=True)
	action_log = models.JSONField(default=list, blank=True)
	metrics = models.JSONField(default=dict, blank=True)
	task_type = models.CharField(max_length=64, blank=True, null=True)
	plan_context = models.JSONField(default=dict, blank=True)
	is_supported = models.BooleanField(default=True)
	unsupported_reason = models.TextField(blank=True, null=True)

	class Meta:
		db_table = 'tasks'
		ordering = ['-created_at']
		indexes = [
			models.Index(fields=['session', 'status']),
			models.Index(fields=['status']),
			models.Index(fields=['created_at']),
		]

	def __str__(self):
		return f"Task {self.id[:8]} - {self.status}"

	@classmethod
	def get_current_task(cls):
		"""Get the currently running task, if any."""
		return cls.objects.filter(status='running').first()

	def mark_running(self):
		"""Mark task as running."""
		from django.utils import timezone
		if self.status not in {self.STATUS_PENDING, self.STATUS_APPROVED}:
			raise ValueError(f"Cannot start task from status {self.status}")
		self.status = self.STATUS_RUNNING
		self.started_at = timezone.now()
		self.save()

	def mark_paused(self):
		"""Mark task as paused."""
		if self.status != self.STATUS_RUNNING:
			raise ValueError(f"Cannot pause task from status {self.status}")
		self.status = self.STATUS_PAUSED
		self.save()

	def mark_completed(self, result_summary: str = '', *, force: bool = False):
		"""Mark task as completed."""
		from django.utils import timezone
		if not force and self.status not in {self.STATUS_RUNNING, self.STATUS_PAUSED}:
			raise ValueError(f"Cannot complete task from status {self.status}")
		self.status = self.STATUS_COMPLETED
		self.completed_at = timezone.now()
		self.result_summary = result_summary
		self.save()

	def mark_failed(self, error_message: str, *, force: bool = False):
		"""Mark task as failed."""
		from django.utils import timezone
		if not force and self.status not in {self.STATUS_RUNNING, self.STATUS_PAUSED}:
			raise ValueError(f"Cannot fail task from status {self.status}")
		self.status = self.STATUS_FAILED
		self.completed_at = timezone.now()
		self.error_message = error_message
		self.save()

	def mark_approval_required(self):
		"""Set status to approval required."""
		self.status = self.STATUS_APPROVAL_REQUIRED
		self.approved = False
		self.save(update_fields=['status', 'approved'])

	def mark_auto_approved(self):
		"""Auto-approve safe tasks."""
		self.status = self.STATUS_APPROVED
		self.approved = True
		self.save(update_fields=['status', 'approved'])

	def mark_cancelled(self, reason: str | None = None):
		"""Cancel a pending task."""
		if self.status in {self.STATUS_COMPLETED, self.STATUS_FAILED, self.STATUS_CANCELLED}:
			raise ValueError(f"Cannot cancel task from status {self.status}")
		self.status = self.STATUS_CANCELLED
		if reason:
			self.error_message = reason
		self.save(update_fields=['status', 'error_message'])

	@property
	def can_execute(self) -> bool:
		"""Return True if task can move into execution."""
		return self.status in {self.STATUS_PENDING, self.STATUS_APPROVED}


class TaskComment(models.Model):
	task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
	author_role = models.CharField(max_length=32, default='analyst')
	message = models.TextField()
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = 'task_comments'
		ordering = ['created_at']

	def __str__(self):
		return f"Comment by {self.author_role} on {self.task_id}"
