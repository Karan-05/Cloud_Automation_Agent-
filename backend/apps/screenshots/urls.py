"""
Screenshot management URL patterns.
"""
from django.urls import path
from apps.screenshots import views

urlpatterns = [
	path('', views.list_screenshots, name='list-screenshots'),
	path('<uuid:screenshot_id>/', views.get_screenshot, name='get-screenshot'),
	path('<uuid:screenshot_id>/image/', views.serve_screenshot_image, name='screenshot-image'),
]
