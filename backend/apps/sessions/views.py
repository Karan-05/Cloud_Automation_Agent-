"""
Session management views.
"""
import logging
from asgiref.sync import async_to_sync
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from apps.sessions.models import BrowserSession
from apps.sessions.serializers import (
	BrowserSessionSerializer,
	SessionStatusSerializer,
	LoginStatusSerializer,
)
from apps.sessions.services.cookie_manager import cookie_manager
from apps.sessions.services.profile_manager import profile_manager
from apps.governance.services import audit_logger
from core.exceptions import NoActiveSessionError, SessionNotFoundError

logger = logging.getLogger(__name__)


@api_view(['POST'])
def start_session(request):
	"""
	Start a new browser session.
	POST /api/sessions/start/
	"""
	try:
		# Deactivate any existing active sessions
		existing_session = BrowserSession.get_active_session()
		if existing_session:
			existing_session.deactivate()

		payload = request.data or {}
		user_role = payload.get('user_role') or BrowserSession.ROLE_CHOICES[1][0] if hasattr(BrowserSession, 'ROLE_CHOICES') else 'analyst'
		if user_role not in dict(BrowserSession.ROLE_CHOICES):
			user_role = 'analyst'
		user_name = payload.get('user_name') or 'demo-user'
		permission_grants = {
			'can_approve': user_role == 'admin',
			'can_modify_infra': user_role in ['admin', 'devops'],
			'can_edit_ml': user_role in ['admin', 'mlops'],
		}

		# Create new session
		session = BrowserSession.objects.create(
			is_active=True,
			user_name=user_name,
			user_role=user_role,
			permission_grants=permission_grants,
		)

		# Create profile directory
		profile_path = profile_manager.create_profile(str(session.id))
		session.profile_path = profile_path
		session.save()

		# Start browser through agent manager
		from apps.agents.services.agent_manager import agent_manager
		async_to_sync(agent_manager.start_session)(session)

		serializer = BrowserSessionSerializer(session)
		audit_logger.log(
			event_type='session.started',
			message=f"{user_role} session started",
			session=session,
			actor_role=user_role,
		)
		return Response({
			'message': 'Session started successfully',
			'session': serializer.data,
		}, status=status.HTTP_201_CREATED)
	except Exception as e:
		logger.error(f"Failed to start session: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_current_session(request):
	"""
	Get current active session info.
	GET /api/sessions/current/
	"""
	session = BrowserSession.get_active_session()

	if session:
		serializer = BrowserSessionSerializer(session)
		response_data = SessionStatusSerializer({
			'has_active_session': True,
			'session': serializer.data,
		}).data
	else:
		response_data = SessionStatusSerializer({
			'has_active_session': False,
			'session': None,
		}).data

	return Response(response_data)


@api_view(['POST'])
def stop_session(request):
	"""
	Stop and cleanup current session.
	POST /api/sessions/stop/
	"""
	try:
		session = BrowserSession.get_active_session()

		if not session:
			raise NoActiveSessionError()

		# Stop browser through agent manager
		from apps.agents.services.agent_manager import agent_manager
		async_to_sync(agent_manager.stop_session)()

		# Deactivate session
		session.deactivate()

		audit_logger.log(
			event_type='session.stopped',
			message=f"{session.user_role} stopped session",
			session=session,
			actor_role=session.user_role,
		)

		return Response({
			'message': 'Session stopped successfully',
		})
	except NoActiveSessionError as e:
		return Response({
			'error': str(e)
		}, status=status.HTTP_409_CONFLICT)
	except Exception as e:
		logger.error(f"Failed to stop session: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_login_status(request):
	"""
	Check if GCP login is complete.
	GET /api/sessions/login-status/
	"""
	session = BrowserSession.get_active_session()

	if not session:
		return Response(LoginStatusSerializer({
			'is_logged_in': False,
			'session_id': None,
			'session': None,
		}).data)

	return Response(LoginStatusSerializer({
		'is_logged_in': session.gcp_logged_in,
		'session_id': str(session.id),
		'session': BrowserSessionSerializer(session).data,
	}).data)


@api_view(['POST'])
def confirm_login(request):
	"""
	User confirms manual login is done.
	POST /api/sessions/confirm-login/
	"""
	try:
		session = BrowserSession.get_active_session()

		if not session:
			raise NoActiveSessionError()

		# Mark as logged in
		session.gcp_logged_in = True
		session.save()

		# Save cookies for future sessions
		from apps.agents.services.agent_manager import agent_manager
		cookies = async_to_sync(agent_manager.get_browser_cookies)()
		if cookies:
			cookie_path = cookie_manager.save_cookies(cookies, str(session.id))
			session.cookies_path = cookie_path
			session.save()

		audit_logger.log(
			event_type='session.login_confirmed',
			message=f"{session.user_role} confirmed login",
			session=session,
			actor_role=session.user_role,
		)

		return Response({
			'message': 'Login confirmed',
			'session_id': str(session.id),
		})
	except NoActiveSessionError as e:
		return Response({
			'error': str(e)
		}, status=status.HTTP_409_CONFLICT)
	except Exception as e:
		logger.error(f"Failed to confirm login: {e}", exc_info=True)
		return Response({
			'error': str(e)
		}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_sessions_overview(request):
	"""
	Return summary of recent sessions for oversight.
	"""
	sessions = BrowserSession.objects.all()[:10]
	serializer = BrowserSessionSerializer(sessions, many=True)
	return Response({
		'sessions': serializer.data,
		'total_active': BrowserSession.objects.filter(is_active=True).count(),
	})
