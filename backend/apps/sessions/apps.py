"""
Sessions app configuration.
"""
from django.apps import AppConfig


class SessionsConfig(AppConfig):
	default_auto_field = 'django.db.models.BigAutoField'
	name = 'apps.sessions'
	label = 'browser_sessions'  # Unique label to avoid conflict with Django's sessions app
	verbose_name = 'Browser Sessions'
