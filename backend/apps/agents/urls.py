"""
Agent control URL patterns.
"""
from django.urls import path
from apps.agents import views

urlpatterns = [
	path('status/', views.get_agent_status, name='agent-status'),
	path('pause/', views.pause_agent, name='pause-agent'),
	path('resume/', views.resume_agent, name='resume-agent'),
	path('browser-info/', views.get_browser_info, name='browser-info'),
]
