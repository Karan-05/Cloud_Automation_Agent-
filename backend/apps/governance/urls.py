"""
Governance URL patterns.
"""
from django.urls import path
from apps.governance import views

urlpatterns = [
	path('logs/', views.list_logs, name='audit-logs'),
	path('metrics/', views.get_metrics, name='audit-metrics'),
]
