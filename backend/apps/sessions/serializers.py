"""
Serializers for session management.
"""
from rest_framework import serializers
from apps.sessions.models import BrowserSession


class BrowserSessionSerializer(serializers.ModelSerializer):
	"""Serializer for BrowserSession model."""

	class Meta:
		model = BrowserSession
		fields = [
			'id',
			'created_at',
			'updated_at',
			'is_active',
			'gcp_logged_in',
			'user_name',
			'user_role',
			'permission_grants',
			'last_url',
			'profile_path',
			'cookies_path',
		]
		read_only_fields = ['id', 'created_at', 'updated_at']


class SessionStatusSerializer(serializers.Serializer):
	"""Serializer for session status response."""
	has_active_session = serializers.BooleanField()
	session = BrowserSessionSerializer(required=False, allow_null=True)


class LoginStatusSerializer(serializers.Serializer):
	"""Serializer for GCP login status."""
	is_logged_in = serializers.BooleanField()
	session_id = serializers.UUIDField(required=False, allow_null=True)
	session = BrowserSessionSerializer(required=False, allow_null=True)
