"""
Session management URL patterns.
"""
from django.urls import path
from apps.sessions import views

urlpatterns = [
	path('start/', views.start_session, name='start-session'),
	path('current/', views.get_current_session, name='current-session'),
	path('stop/', views.stop_session, name='stop-session'),
	path('login-status/', views.get_login_status, name='login-status'),
	path('confirm-login/', views.confirm_login, name='confirm-login'),
	path('overview/', views.get_sessions_overview, name='sessions-overview'),
]
