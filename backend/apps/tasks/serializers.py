"""
Serializers for task management.
"""
from rest_framework import serializers
from apps.tasks.models import Task, TaskComment


class TaskSerializer(serializers.ModelSerializer):
	"""Serializer for Task model."""

	class Meta:
		model = Task
		fields = [
			'id',
			'session',
			'command',
			'plan_steps',
			'task_type',
			'plan_context',
			'is_supported',
			'unsupported_reason',
			'status',
			'is_dry_run',
			'requires_approval',
			'approved',
			'created_by_role',
			'business_summary',
			'created_at',
			'started_at',
			'completed_at',
			'error_message',
			'result_summary',
			'result_payload',
			'action_log',
			'metrics',
		]
		read_only_fields = [
			'id',
			'created_at',
			'started_at',
			'completed_at',
			'error_message',
			'result_summary',
			'result_payload',
			'plan_steps',
			'task_type',
			'plan_context',
			'is_supported',
			'unsupported_reason',
			'created_by_role',
			'action_log',
			'metrics',
		]


class TaskCreateSerializer(serializers.Serializer):
	"""Serializer for creating a new task."""
	command = serializers.CharField(max_length=5000, required=True)
	is_dry_run = serializers.BooleanField(required=False, default=False)
	business_summary = serializers.CharField(required=False, allow_blank=True)


class TaskListSerializer(serializers.ModelSerializer):
	"""Lightweight serializer for task lists."""

	class Meta:
		model = Task
		fields = [
			'id',
			'session',
			'command',
			'plan_steps',
			'task_type',
			'plan_context',
			'is_supported',
			'unsupported_reason',
			'status',
			'is_dry_run',
			'requires_approval',
			'approved',
			'created_by_role',
			'business_summary',
			'created_at',
			'started_at',
			'completed_at',
			'result_summary',
			'result_payload',
			'action_log',
			'metrics',
		]


class TaskCommentSerializer(serializers.ModelSerializer):
	class Meta:
		model = TaskComment
		fields = ['id', 'task', 'author_role', 'message', 'created_at']
		read_only_fields = ['id', 'task', 'author_role', 'created_at']
