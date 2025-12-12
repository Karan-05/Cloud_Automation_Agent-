"""
Django admin for chat app.
"""
from django.contrib import admin
from apps.chat.models import ChatSession, ChatMessage


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
	list_display = ['id', 'session', 'created_at', 'updated_at', 'message_count']
	list_filter = ['created_at']
	readonly_fields = ['id', 'created_at', 'updated_at']
	search_fields = ['id']
	ordering = ['-created_at']
	raw_id_fields = ['session']

	def message_count(self, obj):
		return obj.messages.count()
	message_count.short_description = 'Messages'


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
	list_display = ['id', 'message_type', 'content_preview', 'chat_session', 'task', 'timestamp']
	list_filter = ['message_type', 'timestamp']
	readonly_fields = ['id', 'timestamp']
	search_fields = ['content', 'id']
	ordering = ['-timestamp']
	raw_id_fields = ['chat_session', 'task']

	def content_preview(self, obj):
		"""Show first 100 chars of content."""
		return obj.content[:100] + '...' if len(obj.content) > 100 else obj.content
	content_preview.short_description = 'Content'
