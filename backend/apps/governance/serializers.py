"""
Serializers for governance APIs.
"""
from rest_framework import serializers
from apps.governance.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
	class Meta:
		model = AuditLog
		fields = [
			'id',
			'event_type',
			'actor_role',
			'message',
			'metadata',
			'created_at',
			'session',
			'task',
		]
		read_only_fields = fields


class MetricsSerializer(serializers.Serializer):
	total_tasks = serializers.IntegerField()
	pending_tasks = serializers.IntegerField()
	running_tasks = serializers.IntegerField()
	completed_tasks = serializers.IntegerField()
	failed_tasks = serializers.IntegerField()
	roles = serializers.DictField(child=serializers.IntegerField())
