"""
Health check endpoints for Cloud Console Manager backend.
"""
from django.urls import path
from core import health_views

urlpatterns = [
	path('', health_views.basic_health_check, name='health-check'),
	path('browser/', health_views.browser_health_check, name='browser-health'),
	path('agent/', health_views.agent_health_check, name='agent-health'),
]
