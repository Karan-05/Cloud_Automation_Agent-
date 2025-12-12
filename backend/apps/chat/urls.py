"""
Chat history URL patterns.
"""
from django.urls import path
from apps.chat import views

urlpatterns = [
	path('messages/', views.list_messages, name='list-messages'),
	path('sessions/', views.list_chat_sessions, name='list-chat-sessions'),
	path('sessions/<uuid:session_id>/', views.get_chat_session, name='get-chat-session'),
]
