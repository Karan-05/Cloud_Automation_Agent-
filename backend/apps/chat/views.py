"""
Chat history views.
"""
import logging
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from apps.chat.models import ChatSession, ChatMessage
from apps.chat.serializers import (
	ChatMessageSerializer,
	ChatSessionSerializer,
	ChatSessionWithMessagesSerializer,
)

logger = logging.getLogger(__name__)


@api_view(['GET'])
def list_messages(request):
	"""
	Get all chat messages (paginated).
	GET /api/chat/messages/
	GET /api/chat/messages/?task_id={id}  # Filter by task
	"""
	messages = ChatMessage.objects.all()

	# Filter by task if provided
	task_id = request.query_params.get('task_id')
	if task_id:
		messages = messages.filter(task_id=task_id)

	# Apply pagination
	paginator = PageNumberPagination()
	paginated_messages = paginator.paginate_queryset(messages, request)

	serializer = ChatMessageSerializer(paginated_messages, many=True)
	return paginator.get_paginated_response(serializer.data)


@api_view(['GET'])
def list_chat_sessions(request):
	"""
	List chat sessions.
	GET /api/chat/sessions/
	"""
	chat_sessions = ChatSession.objects.all()

	# Apply pagination
	paginator = PageNumberPagination()
	paginated_sessions = paginator.paginate_queryset(chat_sessions, request)

	serializer = ChatSessionSerializer(paginated_sessions, many=True)
	return paginator.get_paginated_response(serializer.data)


@api_view(['GET'])
def get_chat_session(request, session_id):
	"""
	Get specific chat session with messages.
	GET /api/chat/sessions/{id}/
	"""
	chat_session = get_object_or_404(ChatSession, id=session_id)
	serializer = ChatSessionWithMessagesSerializer(chat_session)
	return Response(serializer.data)
