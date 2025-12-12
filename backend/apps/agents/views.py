"""
Agent control views.
"""
import logging
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from apps.agents.services.agent_manager import agent_manager
from apps.agents.serializers import AgentStatusSerializer, BrowserInfoSerializer
from core.exceptions import BrowserNotStartedError

logger = logging.getLogger(__name__)


@api_view(['GET'])
def get_agent_status(request):
	"""
	Get current agent status.
	GET /api/agent/status/
	"""
	status_data = agent_manager.get_agent_status()
	serializer = AgentStatusSerializer(status_data)
	return Response(serializer.data)


@api_view(['POST'])
async def pause_agent(request):
	"""
	Pause all agent actions.
	POST /api/agent/pause/
	"""
	try:
		await agent_manager.pause_execution()
		return Response({
			'message': 'Agent paused successfully'
		})
	except Exception as e:
		logger.error(f"Failed to pause agent: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
async def resume_agent(request):
	"""
	Resume agent actions.
	POST /api/agent/resume/
	"""
	try:
		await agent_manager.resume_execution()
		return Response({
			'message': 'Agent resumed successfully'
		})
	except Exception as e:
		logger.error(f"Failed to resume agent: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_browser_info(request):
	"""
	Get browser CDP info for frontend embedding.
	GET /api/agent/browser-info/
	"""
	try:
		browser_info = agent_manager.get_browser_cdp_info()
		serializer = BrowserInfoSerializer(browser_info)
		return Response(serializer.data)
	except BrowserNotStartedError as e:
		return Response({
			'error': str(e)
		}, status=status.HTTP_409_CONFLICT)
	except Exception as e:
		logger.error(f"Failed to get browser info: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
