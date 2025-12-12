"""
URL configuration for Cloud Console Manager backend.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core import health_views

urlpatterns = [
	path('admin/', admin.site.urls),
	path('health', health_views.root_health, name='root-health'),

	# API endpoints
	path('api/sessions/', include('apps.sessions.urls')),
	path('api/tasks/', include('apps.tasks.urls')),
	path('api/chat/', include('apps.chat.urls')),
	path('api/screenshots/', include('apps.screenshots.urls')),
	path('api/agent/', include('apps.agents.urls')),
	path('api/audit/', include('apps.governance.urls')),

	# Health check endpoints
	path('api/health/', include('core.health_urls')),
]

# Serve media files in development
if settings.DEBUG:
	urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
