"""
Health check views for Cloud Console Manager backend.
"""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


@require_http_methods(['GET'])
def basic_health_check(request):
	"""
	Basic health check endpoint.
	Returns 200 if the service is running.
	"""
	return JsonResponse({
		'status': 'healthy',
		'service': 'cloud-console-manager-backend',
		'version': '1.0.0',
	})


@require_http_methods(['GET'])
def root_health(request):
	"""
	Short-form health endpoint for frontend liveness probes.
	"""
	return JsonResponse({'status': 'ok'})


@require_http_methods(['GET'])
def browser_health_check(request):
	"""
	Check browser connection status.
	"""
	try:
		# Import here to avoid circular imports
		from apps.agents.services.agent_manager import agent_manager

		browser_status = agent_manager.get_browser_status()

		return JsonResponse({
			'status': 'healthy' if browser_status['is_running'] else 'unhealthy',
			'browser': browser_status,
		})
	except Exception as e:
		logger.error(f"Browser health check failed: {e}")
		return JsonResponse({
			'status': 'unhealthy',
			'error': str(e),
		}, status=503)


@require_http_methods(['GET'])
def agent_health_check(request):
	"""
	Check agent status.
	"""
	try:
		# Import here to avoid circular imports
		from apps.agents.services.agent_manager import agent_manager

		agent_status = agent_manager.get_agent_status()

		return JsonResponse({
			'status': 'healthy',
			'agent': agent_status,
		})
	except Exception as e:
		logger.error(f"Agent health check failed: {e}")
		return JsonResponse({
			'status': 'unhealthy',
			'error': str(e),
		}, status=503)
