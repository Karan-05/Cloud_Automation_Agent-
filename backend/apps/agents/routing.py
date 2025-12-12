"""
WebSocket routing for agents app.
"""
from django.urls import path
from apps.agents import consumers

websocket_urlpatterns = [
	path('ws/agent/', consumers.AgentConsumer.as_asgi()),
]
