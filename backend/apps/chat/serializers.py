"""
Serializers for chat management.
"""
from rest_framework import serializers
from apps.chat.models import ChatSession, ChatMessage


class ChatMessageSerializer(serializers.ModelSerializer):
	"""Serializer for ChatMessage model."""

	class Meta:
		model = ChatMessage
		fields = [
			'id',
			'chat_session',
			'task',
			'message_type',
			'content',
			'metadata',
			'timestamp',
		]
		read_only_fields = ['id', 'timestamp']


class ChatSessionSerializer(serializers.ModelSerializer):
	"""Serializer for ChatSession model."""
	message_count = serializers.SerializerMethodField()

	class Meta:
		model = ChatSession
		fields = [
			'id',
			'session',
			'created_at',
			'updated_at',
			'message_count',
		]
		read_only_fields = ['id', 'created_at', 'updated_at']

	def get_message_count(self, obj):
		return obj.messages.count()


class ChatSessionWithMessagesSerializer(serializers.ModelSerializer):
	"""Serializer for ChatSession with all messages."""
	messages = ChatMessageSerializer(many=True, read_only=True)

	class Meta:
		model = ChatSession
		fields = [
			'id',
			'session',
			'created_at',
			'updated_at',
			'messages',
		]
		read_only_fields = ['id', 'created_at', 'updated_at']
