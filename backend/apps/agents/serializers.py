"""
Serializers for agent control and status.
"""
from rest_framework import serializers


class AgentStatusSerializer(serializers.Serializer):
	"""Serializer for agent status response."""
	status = serializers.CharField()
	is_running = serializers.BooleanField()
	is_paused = serializers.BooleanField()
	current_task_id = serializers.UUIDField(required=False, allow_null=True)


class BrowserInfoSerializer(serializers.Serializer):
	"""Serializer for browser CDP information."""
	cdp_port = serializers.IntegerField()
	ws_endpoint = serializers.CharField()
	is_ready = serializers.BooleanField()
