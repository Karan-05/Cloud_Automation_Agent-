"""
Screenshot management views.
"""
import logging
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.http import FileResponse, Http404
from apps.screenshots.models import Screenshot
from apps.screenshots.serializers import ScreenshotSerializer
from apps.screenshots.services.screenshot_handler import screenshot_handler

logger = logging.getLogger(__name__)


@api_view(['GET'])
def list_screenshots(request):
	"""
	List all screenshots (paginated).
	GET /api/screenshots/
	GET /api/screenshots/?task_id={id}  # Filter by task
	"""
	screenshots = Screenshot.objects.all()

	# Filter by task if provided
	task_id = request.query_params.get('task_id')
	if task_id:
		screenshots = screenshots.filter(task_id=task_id)

	# Apply pagination
	paginator = PageNumberPagination()
	paginated_screenshots = paginator.paginate_queryset(screenshots, request)

	serializer = ScreenshotSerializer(
		paginated_screenshots,
		many=True,
		context={'request': request}
	)
	return paginator.get_paginated_response(serializer.data)


@api_view(['GET'])
def get_screenshot(request, screenshot_id):
	"""
	Get specific screenshot metadata.
	GET /api/screenshots/{id}/
	"""
	screenshot = get_object_or_404(Screenshot, id=screenshot_id)
	serializer = ScreenshotSerializer(screenshot, context={'request': request})
	return Response(serializer.data)


@api_view(['GET'])
def serve_screenshot_image(request, screenshot_id):
	"""
	Serve the actual screenshot image file.
	GET /api/screenshots/{id}/image/
	"""
	try:
		screenshot_path = screenshot_handler.get_screenshot_path(screenshot_id)

		if not screenshot_path:
			raise Http404("Screenshot file not found")

		return FileResponse(
			open(screenshot_path, 'rb'),
			content_type='image/png'
		)

	except Exception as e:
		logger.error(f"Failed to serve screenshot: {e}")
		raise Http404("Screenshot file not found")
