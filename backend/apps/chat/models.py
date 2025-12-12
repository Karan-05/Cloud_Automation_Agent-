"""
Chat models for conversation history and messages.
"""
import uuid
from django.db import models
from apps.sessions.models import BrowserSession
from apps.tasks.models import Task


class ChatSession(models.Model):
	"""
	Groups chat messages for a browser session.
	"""
	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	session = models.ForeignKey(
		BrowserSession,
		on_delete=models.CASCADE,
		related_name='chat_sessions'
	)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		db_table = 'chat_sessions'
		ordering = ['-created_at']

	def __str__(self):
		return f"Chat Session {self.id[:8]}"


class ChatMessage(models.Model):
	"""
	Individual messages in the chat history.
	"""
	MESSAGE_TYPE_CHOICES = [
		('user_command', 'User Command'),
		('agent_thinking', 'Agent Thinking'),
		('agent_action', 'Agent Action'),
		('agent_response', 'Agent Response'),
		('system', 'System'),
		('error', 'Error'),
	]

	id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
	chat_session = models.ForeignKey(
		ChatSession,
		on_delete=models.CASCADE,
		related_name='messages'
	)
	task = models.ForeignKey(
		Task,
		on_delete=models.CASCADE,
		related_name='messages',
		null=True,
		blank=True
	)
	message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES)
	content = models.TextField()
	metadata = models.JSONField(default=dict, blank=True)
	timestamp = models.DateTimeField(auto_now_add=True)

	class Meta:
		db_table = 'chat_messages'
		ordering = ['timestamp']
		indexes = [
			models.Index(fields=['chat_session', 'timestamp']),
			models.Index(fields=['task']),
			models.Index(fields=['message_type']),
		]

	def __str__(self):
		return f"{self.message_type} - {self.timestamp}"
