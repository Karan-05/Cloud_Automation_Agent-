"""
Layer 4: API & Integration Testing

Tests REST API endpoints, WebSocket connections, request/response formats,
authentication, and end-to-end workflows.
"""
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from django.test import TestCase, AsyncClient
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
import pytest
import asyncio

from apps.sessions.models import BrowserSession
from apps.tasks.models import Task
from apps.chat.models import ChatSession, ChatMessage
from apps.screenshots.models import Screenshot

# Try to import WebSocket testing tools, skip if not available
try:
	from channels.testing import WebsocketCommunicator
	from apps.agents.consumers import AgentConsumer
	from apps.agents.routing import websocket_urlpatterns
	from config.asgi import application
	WEBSOCKET_TESTING_AVAILABLE = True
except ImportError:
	WEBSOCKET_TESTING_AVAILABLE = False
	WebsocketCommunicator = None


@pytest.fixture
def api_client():
	"""Create an API client for testing."""
	return APIClient()


@pytest.fixture
def browser_session(db):
	"""Create a test browser session."""
	return BrowserSession.objects.create(
		is_active=True,
		gcp_logged_in=False,
		user_role='analyst',
		user_name='Analyst Demo',
		profile_path='/tmp/test-profile',
		cookies_path='/tmp/test-cookies.json'
	)


@pytest.fixture
def inactive_session(db):
	"""Create an inactive browser session."""
	return BrowserSession.objects.create(
		is_active=False,
		gcp_logged_in=True,
		user_role='analyst',
		user_name='Analyst Demo',
	)


@pytest.fixture
def admin_session(db):
	"""Create an admin browser session."""
	return BrowserSession.objects.create(
		is_active=True,
		gcp_logged_in=True,
		user_role='admin',
		user_name='Admin User',
		profile_path='/tmp/admin-profile',
	)


@pytest.fixture
def task(db, browser_session):
	"""Create a test task."""
	return Task.objects.create(
		session=browser_session,
		command='Navigate to Compute Engine',
		status='pending'
	)


@pytest.fixture
def running_task(db, browser_session):
	"""Create a running task."""
	return Task.objects.create(
		session=browser_session,
		command='Create a VM instance',
		status='running'
	)


@pytest.fixture
def completed_task(db, browser_session):
	"""Create a completed task."""
	task = Task.objects.create(
		session=browser_session,
		command='List all buckets',
		status='completed',
		result_summary='Found 3 buckets'
	)
	return task


@pytest.fixture
def chat_session(db, browser_session):
	"""Create a test chat session."""
	return ChatSession.objects.create(session=browser_session)


@pytest.fixture
def chat_message(db, chat_session, task):
	"""Create a test chat message."""
	return ChatMessage.objects.create(
		chat_session=chat_session,
		task=task,
		message_type='user_command',
		content='Navigate to Compute Engine'
	)


@pytest.fixture
def screenshot(db, task):
	"""Create a test screenshot."""
	return Screenshot.objects.create(
		task=task,
		step_number=1,
		file_path='/tmp/screenshot1.png',
		action_description='Navigated to Compute Engine',
		url_at_capture='https://console.cloud.google.com/compute'
	)


@pytest.fixture
def mock_agent_manager():
	"""Mock agent_manager for testing."""
	with patch('apps.agents.services.agent_manager.agent_manager') as mock:
		mock.start_session = Mock()
		mock.stop_session = Mock()
		mock.pause_execution = AsyncMock()
		mock.resume_execution = AsyncMock()
		mock.stop_execution = AsyncMock()
		mock.get_agent_status = Mock(return_value={
			'state': 'idle',
			'current_task_id': None,
			'is_running': False
		})
		mock.get_browser_status = Mock(return_value={
			'is_running': True,
			'cdp_port': 9222
		})
		mock.get_browser_cdp_info = Mock(return_value={
			'cdp_url': 'http://localhost:9222',
			'ws_url': 'ws://localhost:9222/devtools/browser'
		})
		mock.get_browser_cookies = Mock(return_value=[
			{'name': 'session', 'value': 'test', 'domain': '.google.com'}
		])
		yield mock


@pytest.fixture
def mock_profile_manager():
	"""Mock profile_manager for testing."""
	with patch('apps.sessions.services.profile_manager.profile_manager') as mock:
		mock.create_profile = Mock(return_value='/tmp/test-profile')
		yield mock


@pytest.fixture
def mock_cookie_manager():
	"""Mock cookie_manager for testing."""
	with patch('apps.sessions.services.cookie_manager.cookie_manager') as mock:
		mock.save_cookies = Mock(return_value='/tmp/test-cookies.json')
		yield mock


@pytest.fixture
def mock_task_executor():
	"""Mock task_executor for testing."""
	with patch('apps.tasks.services.task_executor.task_executor') as mock:
		mock.is_executing = Mock(return_value=False)
		mock.start_execution = Mock()
		yield mock


@pytest.fixture
def mock_task_queue():
	"""Mock task_queue for testing."""
	with patch('apps.tasks.services.task_queue.task_queue') as mock:
		mock.enqueue = Mock()
		mock.dequeue = Mock(return_value=None)
		mock.contains = Mock(return_value=False)
		yield mock


@pytest.fixture
def mock_screenshot_handler():
	"""Mock screenshot_handler for testing."""
	with patch('apps.screenshots.services.screenshot_handler.screenshot_handler') as mock:
		# Create a temporary screenshot file
		temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
		temp_file.write(b'fake image data')
		temp_file.close()
		
		mock.get_screenshot_path = Mock(return_value=temp_file.name)
		yield mock


# ============================================================================
# 4.1 Session Management API Tests
# ============================================================================

class TestSessionManagementAPI:
	"""Test browser session CRUD operations."""

	def test_start_session_creates_new_session(self, api_client, mock_agent_manager, mock_profile_manager):
		"""Test POST /api/sessions/start/ creates new session."""
		response = api_client.post('/api/sessions/start/')
		
		assert response.status_code == status.HTTP_201_CREATED
		data = response.json()
		assert 'session' in data
		assert data['message'] == 'Session started successfully'
		assert data['session']['is_active'] is True
		assert data['session']['gcp_logged_in'] is False
		assert 'id' in data['session']
		mock_agent_manager.start_session.assert_called_once()

	def test_start_session_deactivates_existing(self, api_client, browser_session, mock_agent_manager, mock_profile_manager):
		"""Test starting new session deactivates existing active session."""
		assert browser_session.is_active is True
		
		response = api_client.post('/api/sessions/start/')
		
		assert response.status_code == status.HTTP_201_CREATED
		browser_session.refresh_from_db()
		assert browser_session.is_active is False

	def test_get_current_session_with_active(self, api_client, browser_session):
		"""Test GET /api/sessions/current/ returns active session."""
		response = api_client.get('/api/sessions/current/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['has_active_session'] is True
		assert data['session']['id'] == str(browser_session.id)
		assert data['session']['is_active'] is True

	def test_get_current_session_without_active(self, api_client, inactive_session):
		"""Test GET /api/sessions/current/ returns None when no active session."""
		response = api_client.get('/api/sessions/current/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['has_active_session'] is False
		assert data['session'] is None

	def test_stop_session_success(self, api_client, browser_session, mock_agent_manager):
		"""Test POST /api/sessions/stop/ stops active session."""
		response = api_client.post('/api/sessions/stop/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Session stopped successfully'
		browser_session.refresh_from_db()
		assert browser_session.is_active is False
		mock_agent_manager.stop_session.assert_called_once()

	def test_stop_session_no_active(self, api_client, inactive_session):
		"""Test stopping session when no active session exists."""
		response = api_client.post('/api/sessions/stop/')
		
		assert response.status_code == status.HTTP_409_CONFLICT
		data = response.json()
		assert 'error' in data

	def test_get_login_status_logged_in(self, api_client, browser_session):
		"""Test GET /api/sessions/login-status/ returns login status."""
		browser_session.gcp_logged_in = True
		browser_session.save()
		
		response = api_client.get('/api/sessions/login-status/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['is_logged_in'] is True
		assert data['session_id'] == str(browser_session.id)

	def test_get_login_status_not_logged_in(self, api_client, browser_session):
		"""Test login status when not logged in."""
		response = api_client.get('/api/sessions/login-status/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['is_logged_in'] is False

	def test_get_login_status_no_session(self, api_client, inactive_session):
		"""Test login status when no active session."""
		response = api_client.get('/api/sessions/login-status/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['is_logged_in'] is False
		assert data['session_id'] is None

	def test_confirm_login_success(self, api_client, browser_session, mock_agent_manager, mock_cookie_manager):
		"""Test POST /api/sessions/confirm-login/ confirms login."""
		response = api_client.post('/api/sessions/confirm-login/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Login confirmed'
		browser_session.refresh_from_db()
		assert browser_session.gcp_logged_in is True
		assert browser_session.cookies_path is not None

	def test_confirm_login_no_active_session(self, api_client, inactive_session):
		"""Test confirming login when no active session."""
		response = api_client.post('/api/sessions/confirm-login/')
		
		assert response.status_code == status.HTTP_409_CONFLICT
		data = response.json()
		assert 'error' in data


# ============================================================================
# 4.2 Task Management API Tests
# ============================================================================

class TestTaskManagementAPI:
	"""Test task creation and status management."""

	def test_create_task_success(self, api_client, browser_session):
		"""Test POST /api/tasks/ creates new task."""
		response = api_client.post('/api/tasks/', {
			'command': 'Navigate to Compute Engine'
		}, format='json')
		
		assert response.status_code == status.HTTP_201_CREATED
		data = response.json()
		assert 'task' in data
		assert data['message'] == 'Task created successfully'
		assert data['task']['command'] == 'Navigate to Compute Engine'
		assert data['task']['status'] == 'pending'
		assert data['task']['is_supported'] is False
		assert data['task']['task_type'] is None
		assert data['task']['session'] == str(browser_session.id)

	def test_create_task_supported_plan(self, api_client, browser_session):
		"""Supported commands should be auto-approved and classified."""
		response = api_client.post('/api/tasks/', {
			'command': 'List projects in the organization'
		}, format='json')

		assert response.status_code == status.HTTP_201_CREATED
		task_data = response.json()['task']
		assert task_data['task_type'] == 'list_projects'
		assert task_data['is_supported'] is True
		assert task_data['status'] == 'approved'
		assert isinstance(task_data['plan_steps'], list) and len(task_data['plan_steps']) > 0

	def test_create_task_requires_project_for_service_accounts(self, api_client, browser_session):
		response = api_client.post('/api/tasks/', {
			'command': 'List service accounts now'
		}, format='json')

		assert response.status_code == status.HTTP_201_CREATED
		task_data = response.json()['task']
		assert task_data['is_supported'] is False
		assert 'project id' in (task_data['unsupported_reason'] or '').lower()

	def test_create_task_no_active_session(self, api_client, inactive_session):
		"""Test creating task without active session."""
		response = api_client.post('/api/tasks/', {
			'command': 'Test command'
		}, format='json')
		
		assert response.status_code == status.HTTP_409_CONFLICT
		data = response.json()
		assert 'error' in data

	def test_create_task_missing_command(self, api_client, browser_session):
		"""Test creating task without command field."""
		response = api_client.post('/api/tasks/', {}, format='json')
		
		assert response.status_code == status.HTTP_400_BAD_REQUEST

	def test_create_task_command_too_long(self, api_client, browser_session):
		"""Test creating task with command exceeding max length."""
		long_command = 'A' * 5001  # Exceeds max_length=5000
		response = api_client.post('/api/tasks/', {
			'command': long_command
		}, format='json')
		
		assert response.status_code == status.HTTP_400_BAD_REQUEST

	def test_create_task_with_dry_run(self, api_client, browser_session):
		response = api_client.post('/api/tasks/', {
			'command': 'Plan network changes',
			'is_dry_run': True,
			'business_summary': 'Change request preview',
		}, format='json')
		assert response.status_code == status.HTTP_201_CREATED
		data = response.json()
		assert data['task']['is_dry_run'] is True
		assert data['task']['plan_steps']

	def test_execute_task_requires_approval(self, api_client, browser_session):
		response = api_client.post('/api/tasks/', {
			'command': 'Delete production database snapshot',
		}, format='json')
		task_id = response.json()['task']['id']
		exec_response = api_client.post(f'/api/tasks/{task_id}/execute/')
		assert exec_response.status_code == status.HTTP_409_CONFLICT

	def test_admin_can_approve_task(self, api_client, admin_session):
		response = api_client.post('/api/tasks/', {
			'command': 'Delete obsolete VM',
		}, format='json')
		task_id = response.json()['task']['id']
		approve = api_client.post(f'/api/tasks/{task_id}/approve/')
		assert approve.status_code == status.HTTP_200_OK
		exec_response = api_client.post(f'/api/tasks/{task_id}/execute/')
		assert exec_response.status_code == status.HTTP_200_OK

	def test_task_comments_flow(self, api_client, browser_session):
		response = api_client.post('/api/tasks/', {
			'command': 'Create dashboard',
		}, format='json')
		task_id = response.json()['task']['id']
		create_comment = api_client.post(f'/api/tasks/{task_id}/comments/', {'message': 'Looks good'}, format='json')
		assert create_comment.status_code == status.HTTP_201_CREATED
		list_comments = api_client.get(f'/api/tasks/{task_id}/comments/')
		assert list_comments.status_code == status.HTTP_200_OK
		assert list_comments.json()[0]['message'] == 'Looks good'

	def test_task_evidence_endpoint(self, api_client, screenshot):
		task_id = str(screenshot.task.id)
		response = api_client.get(f'/api/tasks/{task_id}/evidence/')
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['screenshots']

	def test_task_list_filtered_by_role(self, api_client, browser_session, db):
		Task.objects.create(session=browser_session, command='Analyst task')
		other_session = BrowserSession.objects.create(
			is_active=False,
			user_role='mlops',
			gcp_logged_in=True
		)
		Task.objects.create(session=other_session, command='MLOps task', created_by_role='mlops')

		response = api_client.get('/api/tasks/')
		assert response.status_code == status.HTTP_200_OK
		results = response.json()['results']
		assert all(task['created_by_role'] == 'analyst' for task in results)

	def test_execute_task_success(self, api_client, browser_session, mock_task_queue, mock_task_executor):
		"""Test POST /api/tasks/{id}/execute/ schedules execution."""
		create_response = api_client.post('/api/tasks/', {
			'command': 'Navigate to Compute Engine'
		}, format='json')
		task_id = create_response.json()['task']['id']
		task = Task.objects.get(id=task_id)
		mock_task_queue.dequeue.return_value = task

		response = api_client.post(f'/api/tasks/{task_id}/execute/')

		assert response.status_code == status.HTTP_200_OK
		mock_task_queue.enqueue.assert_called_once_with(task)
		mock_task_executor.start_execution.assert_called_once_with(task)

	def test_execute_task_not_pending(self, api_client, browser_session, mock_task_queue):
		"""Test executing non-pending task returns conflict."""
		task = Task.objects.create(
			session=browser_session,
			command='Already running',
			status='running'
		)

		response = api_client.post(f'/api/tasks/{task.id}/execute/')

		assert response.status_code == status.HTTP_409_CONFLICT
		assert 'error' in response.json()

	def test_execute_task_rejects_unsupported(self, api_client, browser_session, mock_task_queue):
		task = Task.objects.create(
			session=browser_session,
			command='Unsupported',
			status='pending',
			is_supported=False,
			unsupported_reason='Not implemented',
		)

		response = api_client.post(f'/api/tasks/{task.id}/execute/')

		assert response.status_code == status.HTTP_400_BAD_REQUEST
		assert 'not supported' in response.json()['error'].lower()

	def test_execute_task_inactive_session(self, api_client, browser_session, mock_task_queue):
		"""Test executing task with inactive session."""
		browser_session.is_active = False
		browser_session.save()
		task = Task.objects.create(
			session=browser_session,
			command='Test',
			status='pending'
		)

		response = api_client.post(f'/api/tasks/{task.id}/execute/')

		assert response.status_code == status.HTTP_409_CONFLICT

	def test_execute_task_already_queued(self, api_client, browser_session, mock_task_queue):
		"""Test executing task already queued."""
		task = Task.objects.create(
			session=browser_session,
			command='Test',
			status='pending'
		)
		mock_task_queue.contains.return_value = True

		response = api_client.post(f'/api/tasks/{task.id}/execute/')

		assert response.status_code == status.HTTP_200_OK
		assert response.json()['message'] == 'Task already queued'

	def test_list_tasks_pagination(self, api_client, browser_session):
		"""Test GET /api/tasks/ returns paginated list."""
		# Create multiple tasks
		for i in range(15):
			Task.objects.create(
				session=browser_session,
				command=f'Task {i}',
				status='pending'
			)
		
		response = api_client.get('/api/tasks/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'results' in data
		assert 'count' in data
		assert 'next' in data
		assert 'previous' in data

	def test_list_tasks_filtering(self, api_client, browser_session):
		"""Test filtering tasks by status."""
		Task.objects.create(session=browser_session, command='Task 1', status='pending')
		Task.objects.create(session=browser_session, command='Task 2', status='running')
		Task.objects.create(session=browser_session, command='Task 3', status='completed')
		
		response = api_client.get('/api/tasks/?status=running')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert len(data['results']) == 1
		assert data['results'][0]['status'] == 'running'

	def test_list_tasks_capability_filter(self, api_client, browser_session):
		"""Ensure task_type filter returns only matching capabilities."""
		Task.objects.create(session=browser_session, command='List VMs', status='pending', task_type='list_vms')
		Task.objects.create(session=browser_session, command='List projects', status='pending', task_type='list_projects')

		response = api_client.get('/api/tasks/?task_type=list_vms')

		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert len(data['results']) == 1
		assert data['results'][0]['task_type'] == 'list_vms'

	def test_get_task_details(self, api_client, task):
		"""Test GET /api/tasks/{id}/ returns task details."""
		response = api_client.get(f'/api/tasks/{task.id}/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['id'] == str(task.id)
		assert data['command'] == task.command
		assert data['status'] == task.status

	def test_get_task_not_found(self, api_client):
		"""Test getting non-existent task returns 404."""
		import uuid
		fake_id = uuid.uuid4()
		response = api_client.get(f'/api/tasks/{fake_id}/')
		
		assert response.status_code == status.HTTP_404_NOT_FOUND

	def test_get_current_task(self, api_client, running_task):
		"""Test GET /api/tasks/current/ returns running task."""
		response = api_client.get('/api/tasks/current/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['has_current_task'] is True
		assert data['task']['id'] == str(running_task.id)

	def test_get_current_task_none(self, api_client, completed_task):
		"""Test getting current task when none running."""
		response = api_client.get('/api/tasks/current/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['has_current_task'] is False
		assert data['task'] is None

	@pytest.mark.asyncio
	async def test_pause_task_success(self, running_task, mock_agent_manager):
		"""Test POST /api/tasks/{id}/pause/ pauses task."""
		async_client = AsyncClient()
		response = await async_client.post(f'/api/tasks/{running_task.id}/pause/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Task paused successfully'
		running_task.refresh_from_db()
		assert running_task.status == 'paused'

	@pytest.mark.asyncio
	async def test_pause_task_not_running(self, task, mock_agent_manager):
		"""Test pausing task that is not running."""
		async_client = AsyncClient()
		response = await async_client.post(f'/api/tasks/{task.id}/pause/')
		
		assert response.status_code == status.HTTP_409_CONFLICT
		data = response.json()
		assert 'error' in data

	@pytest.mark.asyncio
	async def test_resume_task_success(self, browser_session, mock_agent_manager):
		"""Test POST /api/tasks/{id}/resume/ resumes task."""
		paused_task = Task.objects.create(
			session=browser_session,
			command='Paused task',
			status='paused'
		)
		
		async_client = AsyncClient()
		response = await async_client.post(f'/api/tasks/{paused_task.id}/resume/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Task resumed successfully'
		paused_task.refresh_from_db()
		assert paused_task.status == 'running'

	@pytest.mark.asyncio
	async def test_resume_task_not_paused(self, running_task, mock_agent_manager):
		"""Test resuming task that is not paused."""
		async_client = AsyncClient()
		response = await async_client.post(f'/api/tasks/{running_task.id}/resume/')
		
		assert response.status_code == status.HTTP_409_CONFLICT

	@pytest.mark.asyncio
	async def test_cancel_task_success(self, running_task, mock_agent_manager):
		"""Test POST /api/tasks/{id}/cancel/ cancels task."""
		async_client = AsyncClient()
		response = await async_client.post(f'/api/tasks/{running_task.id}/cancel/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Task cancelled successfully'
		running_task.refresh_from_db()
		assert running_task.status == 'failed'
		assert 'cancelled' in running_task.error_message.lower()

	@pytest.mark.asyncio
	async def test_cancel_task_already_completed(self, completed_task, mock_agent_manager):
		"""Test cancelling already completed task."""
		async_client = AsyncClient()
		response = await async_client.post(f'/api/tasks/{completed_task.id}/cancel/')
		
		assert response.status_code == status.HTTP_409_CONFLICT

	def test_get_task_screenshots(self, api_client, task, screenshot):
		"""Test GET /api/tasks/{id}/screenshots/ returns task screenshots."""
		response = api_client.get(f'/api/tasks/{task.id}/screenshots/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['task_id'] == str(task.id)
		assert len(data['screenshots']) == 1
		assert data['screenshots'][0]['id'] == str(screenshot.id)


# ============================================================================
# 4.3 Chat API Tests
# ============================================================================

class TestChatAPI:
	"""Test conversation history retrieval."""

	def test_list_messages_pagination(self, api_client, chat_message):
		"""Test GET /api/chat/messages/ returns paginated messages."""
		# Create more messages
		for i in range(15):
			ChatMessage.objects.create(
				chat_session=chat_message.chat_session,
				task=chat_message.task,
				message_type='agent_action',
				content=f'Message {i}'
			)
		
		response = api_client.get('/api/chat/messages/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'results' in data
		assert 'count' in data

	def test_list_messages_filter_by_task(self, api_client, chat_session, task):
		"""Test filtering messages by task_id."""
		# Create messages for different tasks
		other_task = Task.objects.create(
			session=task.session,
			command='Other task',
			status='pending'
		)
		
		ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='user_command',
			content='Message for task 1'
		)
		ChatMessage.objects.create(
			chat_session=chat_session,
			task=other_task,
			message_type='user_command',
			content='Message for task 2'
		)
		
		response = api_client.get(f'/api/chat/messages/?task_id={task.id}')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert len(data['results']) == 1
		assert data['results'][0]['content'] == 'Message for task 1'

	def test_list_messages_ordering(self, api_client, chat_session, task):
		"""Test messages are ordered by timestamp."""
		from django.utils import timezone
		import time
		
		msg1 = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='user_command',
			content='First message'
		)
		time.sleep(0.01)  # Small delay to ensure different timestamps
		msg2 = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='agent_response',
			content='Second message'
		)
		
		response = api_client.get('/api/chat/messages/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		messages = data['results']
		# Should be ordered by timestamp (oldest first)
		assert messages[0]['content'] == 'First message'
		assert messages[1]['content'] == 'Second message'

	def test_list_chat_sessions(self, api_client, chat_session):
		"""Test GET /api/chat/sessions/ returns chat sessions."""
		response = api_client.get('/api/chat/sessions/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'results' in data
		assert len(data['results']) == 1
		assert data['results'][0]['id'] == str(chat_session.id)

	def test_get_chat_session_with_messages(self, api_client, chat_session, chat_message):
		"""Test GET /api/chat/sessions/{id}/ returns session with messages."""
		response = api_client.get(f'/api/chat/sessions/{chat_session.id}/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['id'] == str(chat_session.id)
		assert 'messages' in data
		assert len(data['messages']) == 1
		assert data['messages'][0]['id'] == str(chat_message.id)

	def test_get_chat_session_not_found(self, api_client):
		"""Test getting non-existent chat session returns 404."""
		import uuid
		fake_id = uuid.uuid4()
		response = api_client.get(f'/api/chat/sessions/{fake_id}/')
		
		assert response.status_code == status.HTTP_404_NOT_FOUND

	def test_message_metadata_serialization(self, api_client, chat_session, task):
		"""Test message metadata JSONField serialization."""
		metadata = {
			'action': 'click',
			'element': {'tag': 'button', 'id': 'submit'},
			'nested': {'deep': {'value': 123}}
		}
		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='agent_action',
			content='Action performed',
			metadata=metadata
		)
		
		response = api_client.get('/api/chat/messages/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		found_message = next(m for m in data['results'] if m['id'] == str(message.id))
		assert found_message['metadata'] == metadata


# ============================================================================
# 4.4 Screenshot API Tests
# ============================================================================

class TestScreenshotAPI:
	"""Test screenshot storage and retrieval."""

	def test_list_screenshots_pagination(self, api_client, task):
		"""Test GET /api/screenshots/ returns paginated screenshots."""
		# Create multiple screenshots
		for i in range(15):
			Screenshot.objects.create(
				task=task,
				step_number=i + 1,
				file_path=f'/tmp/screenshot{i}.png',
				action_description=f'Step {i + 1}',
				url_at_capture='https://console.cloud.google.com'
			)
		
		response = api_client.get('/api/screenshots/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'results' in data
		assert 'count' in data

	def test_list_screenshots_filter_by_task(self, api_client, browser_session):
		"""Test filtering screenshots by task_id."""
		task1 = Task.objects.create(
			session=browser_session,
			command='Task 1',
			status='completed'
		)
		task2 = Task.objects.create(
			session=browser_session,
			command='Task 2',
			status='completed'
		)
		
		Screenshot.objects.create(
			task=task1,
			step_number=1,
			file_path='/tmp/screenshot1.png',
			action_description='Task 1 screenshot',
			url_at_capture='https://console.cloud.google.com'
		)
		Screenshot.objects.create(
			task=task2,
			step_number=1,
			file_path='/tmp/screenshot2.png',
			action_description='Task 2 screenshot',
			url_at_capture='https://console.cloud.google.com'
		)
		
		response = api_client.get(f'/api/screenshots/?task_id={task1.id}')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert len(data['results']) == 1
		assert 'Task 1 screenshot' in data['results'][0]['action_description']

	def test_get_screenshot_metadata(self, api_client, screenshot):
		"""Test GET /api/screenshots/{id}/ returns screenshot metadata."""
		response = api_client.get(f'/api/screenshots/{screenshot.id}/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['id'] == str(screenshot.id)
		assert data['step_number'] == screenshot.step_number
		assert data['action_description'] == screenshot.action_description
		assert data['url_at_capture'] == screenshot.url_at_capture

	def test_get_screenshot_not_found(self, api_client):
		"""Test getting non-existent screenshot returns 404."""
		import uuid
		fake_id = uuid.uuid4()
		response = api_client.get(f'/api/screenshots/{fake_id}/')
		
		assert response.status_code == status.HTTP_404_NOT_FOUND

	def test_serve_screenshot_image(self, api_client, screenshot, mock_screenshot_handler):
		"""Test GET /api/screenshots/{id}/image/ serves image file."""
		response = api_client.get(f'/api/screenshots/{screenshot.id}/image/')
		
		assert response.status_code == status.HTTP_200_OK
		assert response['Content-Type'] == 'image/png'
		assert len(response.content) > 0

	def test_serve_screenshot_image_not_found(self, api_client, screenshot):
		"""Test serving screenshot when file doesn't exist."""
		with patch('apps.screenshots.services.screenshot_handler.screenshot_handler') as mock:
			mock.get_screenshot_path = Mock(return_value=None)
			
			response = api_client.get(f'/api/screenshots/{screenshot.id}/image/')
			
			assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# 4.5 Agent Control API Tests
# ============================================================================

class TestAgentControlAPI:
	"""Test real-time agent control endpoints."""

	def test_get_agent_status(self, api_client, mock_agent_manager):
		"""Test GET /api/agent/status/ returns agent status."""
		response = api_client.get('/api/agent/status/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'state' in data
		assert 'current_task_id' in data
		assert 'is_running' in data

	@pytest.mark.asyncio
	async def test_pause_agent(self, mock_agent_manager):
		"""Test POST /api/agent/pause/ pauses agent."""
		async_client = AsyncClient()
		response = await async_client.post('/api/agent/pause/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Agent paused successfully'
		mock_agent_manager.pause_execution.assert_called_once()

	@pytest.mark.asyncio
	async def test_resume_agent(self, mock_agent_manager):
		"""Test POST /api/agent/resume/ resumes agent."""
		async_client = AsyncClient()
		response = await async_client.post('/api/agent/resume/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['message'] == 'Agent resumed successfully'
		mock_agent_manager.resume_execution.assert_called_once()

	def test_get_browser_info_success(self, api_client, mock_agent_manager):
		"""Test GET /api/agent/browser-info/ returns CDP info."""
		response = api_client.get('/api/agent/browser-info/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'cdp_url' in data
		assert 'ws_url' in data
		assert data['cdp_url'] == 'http://localhost:9222'

	def test_get_browser_info_not_started(self, api_client):
		"""Test getting browser info when browser not started."""
		with patch('apps.agents.services.agent_manager.agent_manager') as mock:
			from core.exceptions import BrowserNotStartedError
			mock.get_browser_cdp_info = Mock(side_effect=BrowserNotStartedError('Browser not started'))
			
			response = api_client.get('/api/agent/browser-info/')
			
			assert response.status_code == status.HTTP_409_CONFLICT
			data = response.json()
			assert 'error' in data


# ============================================================================
# 4.6 WebSocket Integration Tests
# ============================================================================

@pytest.mark.skipif(not WEBSOCKET_TESTING_AVAILABLE, reason="WebSocket testing dependencies not available")
class TestWebSocketIntegration:
	"""Test real-time event streaming via WebSockets."""

	@pytest.mark.asyncio
	async def test_websocket_connection(self):
		"""Test WebSocket connection establishment."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		
		assert connected is True
		await communicator.disconnect()

	@pytest.mark.asyncio
	async def test_websocket_receive_task_submit(self, browser_session):
		"""Test receiving task submission via WebSocket."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		assert connected is True
		
		message = {
			'type': 'task.submit',
			'payload': {
				'command': 'Navigate to Compute Engine'
			}
		}
		
		await communicator.send_json_to(message)
		
		response = await communicator.receive_json_from()
		assert response['type'] == 'success'
		assert 'task_id' in response['payload']
		
		await communicator.disconnect()

	@pytest.mark.asyncio
	async def test_websocket_receive_agent_pause(self):
		"""Test receiving agent pause command via WebSocket."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		assert connected is True
		
		with patch('apps.agents.services.agent_manager.agent_manager') as mock:
			mock.pause_execution = AsyncMock()
			
			message = {
				'type': 'agent.pause',
				'payload': {}
			}
			
			await communicator.send_json_to(message)
			
			response = await communicator.receive_json_from()
			assert response['type'] == 'success'
			mock.pause_execution.assert_called_once()
		
		await communicator.disconnect()

	@pytest.mark.asyncio
	async def test_websocket_receive_agent_resume(self):
		"""Test receiving agent resume command via WebSocket."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		assert connected is True
		
		with patch('apps.agents.services.agent_manager.agent_manager') as mock:
			mock.resume_execution = AsyncMock()
			
			message = {
				'type': 'agent.resume',
				'payload': {}
			}
			
			await communicator.send_json_to(message)
			
			response = await communicator.receive_json_from()
			assert response['type'] == 'success'
			mock.resume_execution.assert_called_once()
		
		await communicator.disconnect()

	@pytest.mark.asyncio
	async def test_websocket_receive_invalid_json(self):
		"""Test handling invalid JSON in WebSocket message."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		assert connected is True
		
		await communicator.send_to(text_data='invalid json')
		
		response = await communicator.receive_json_from()
		assert response['type'] == 'error'
		assert 'error' in response['payload']
		
		await communicator.disconnect()

	@pytest.mark.asyncio
	async def test_websocket_receive_unknown_message_type(self):
		"""Test handling unknown message type."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		assert connected is True
		
		message = {
			'type': 'unknown.type',
			'payload': {}
		}
		
		await communicator.send_json_to(message)
		
		# Should not crash, but may not respond
		await communicator.disconnect()

	@pytest.mark.asyncio
	async def test_websocket_agent_event_broadcast(self):
		"""Test agent events are broadcast to WebSocket clients."""
		communicator = WebsocketCommunicator(application, '/ws/agent/')
		connected, subprotocol = await communicator.connect()
		assert connected is True
		
		# Simulate agent event
		event = {
			'type': 'agent_event',
			'event_type': 'browser_ready',
			'payload': {
				'cdp_port': 9222,
				'ws_url': 'ws://localhost:9222'
			},
			'timestamp': '2025-11-26T10:00:00Z'
		}
		
		await communicator.channel_layer.group_send(
			'agent_updates',
			event
		)
		
		response = await communicator.receive_json_from()
		assert response['type'] == 'browser_ready'
		assert 'cdp_port' in response['payload']
		
		await communicator.disconnect()


# ============================================================================
# 4.7 Health & Monitoring API Tests
# ============================================================================

class TestHealthAPI:
	"""Test system health endpoints."""

	def test_basic_health_check(self, api_client):
		"""Test GET /api/health/ returns basic health status."""
		response = api_client.get('/api/health/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['status'] == 'healthy'
		assert data['service'] == 'cloud-console-manager-backend'
		assert 'version' in data

	def test_browser_health_check_running(self, api_client, mock_agent_manager):
		"""Test GET /api/health/browser/ returns browser status."""
		mock_agent_manager.get_browser_status.return_value = {
			'is_running': True,
			'cdp_port': 9222
		}
		
		response = api_client.get('/api/health/browser/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['status'] == 'healthy'
		assert 'browser' in data
		assert data['browser']['is_running'] is True

	def test_browser_health_check_not_running(self, api_client, mock_agent_manager):
		"""Test browser health check when browser not running."""
		mock_agent_manager.get_browser_status.return_value = {
			'is_running': False
		}
		
		response = api_client.get('/api/health/browser/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['status'] == 'unhealthy'

	def test_browser_health_check_error(self, api_client):
		"""Test browser health check error handling."""
		with patch('apps.agents.services.agent_manager.agent_manager') as mock:
			mock.get_browser_status = Mock(side_effect=Exception('Browser error'))
			
			response = api_client.get('/api/health/browser/')
			
			assert response.status_code == 503
			data = response.json()
			assert data['status'] == 'unhealthy'
			assert 'error' in data

	def test_agent_health_check(self, api_client, mock_agent_manager):
		"""Test GET /api/health/agent/ returns agent status."""
		response = api_client.get('/api/health/agent/')
		
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert data['status'] == 'healthy'
		assert 'agent' in data
		assert 'state' in data['agent']

	def test_agent_health_check_error(self, api_client):
		"""Test agent health check error handling."""
		with patch('apps.agents.services.agent_manager.agent_manager') as mock:
			mock.get_agent_status = Mock(side_effect=Exception('Agent error'))
			
			response = api_client.get('/api/health/agent/')
			
			assert response.status_code == 503
			data = response.json()
			assert data['status'] == 'unhealthy'


# ============================================================================
# 4.8 Error Handling & Validation Tests
# ============================================================================

class TestErrorHandling:
	"""Test API error responses and input validation."""

	def test_invalid_json_returns_400(self, api_client):
		"""Test malformed JSON returns 400."""
		response = api_client.post(
			'/api/tasks/',
			data='invalid json',
			content_type='application/json'
		)
		
		assert response.status_code == status.HTTP_400_BAD_REQUEST

	def test_missing_required_fields(self, api_client, browser_session):
		"""Test missing required fields return validation errors."""
		response = api_client.post('/api/tasks/', {}, format='json')
		
		assert response.status_code == status.HTTP_400_BAD_REQUEST
		data = response.json()
		assert 'command' in str(data).lower()

	def test_invalid_uuid_format(self, api_client):
		"""Test invalid UUID format returns 400."""
		response = api_client.get('/api/tasks/invalid-uuid/')
		
		assert response.status_code == status.HTTP_404_NOT_FOUND

	def test_not_found_returns_404(self, api_client):
		"""Test non-existent resource returns 404."""
		import uuid
		fake_id = uuid.uuid4()
		response = api_client.get(f'/api/tasks/{fake_id}/')
		
		assert response.status_code == status.HTTP_404_NOT_FOUND

	def test_method_not_allowed(self, api_client):
		"""Test unsupported HTTP methods return 405."""
		# DELETE is not supported on /api/tasks/
		response = api_client.delete('/api/tasks/')
		
		assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED

	def test_error_response_format(self, api_client, inactive_session):
		"""Test error responses have consistent format."""
		response = api_client.post('/api/sessions/stop/')
		
		assert response.status_code == status.HTTP_409_CONFLICT
		data = response.json()
		assert 'error' in data
		assert isinstance(data['error'], str)


# ============================================================================
# 4.9 End-to-End Workflow Tests
# ============================================================================

class TestEndToEndWorkflows:
	"""Test complete user workflows across multiple APIs."""

	def test_new_session_workflow(self, api_client, mock_agent_manager, mock_profile_manager):
		"""Test complete new session creation workflow."""
		# 1. Create session
		response = api_client.post('/api/sessions/start/')
		assert response.status_code == status.HTTP_201_CREATED
		session_data = response.json()['session']
		session_id = session_data['id']
		
		# 2. Get current session
		response = api_client.get('/api/sessions/current/')
		assert response.status_code == status.HTTP_200_OK
		assert response.json()['session']['id'] == session_id
		
		# 3. Check login status
		response = api_client.get('/api/sessions/login-status/')
		assert response.status_code == status.HTTP_200_OK
		assert response.json()['is_logged_in'] is False
		
		# 4. Confirm login
		response = api_client.post('/api/sessions/confirm-login/')
		assert response.status_code == status.HTTP_200_OK
		
		# 5. Verify login status updated
		response = api_client.get('/api/sessions/login-status/')
		assert response.status_code == status.HTTP_200_OK
		assert response.json()['is_logged_in'] is True

	def test_task_execution_workflow(self, api_client, browser_session, mock_task_queue, mock_task_executor):
		"""Test complete task execution workflow."""
		# 1. Create task
		create_response = api_client.post('/api/tasks/', {
			'command': 'Navigate to Compute Engine'
		}, format='json')
		assert create_response.status_code == status.HTTP_201_CREATED
		task_id = create_response.json()['task']['id']
		task = Task.objects.get(id=task_id)
		mock_task_queue.dequeue.return_value = task

		# 2. Trigger execution
		response = api_client.post(f'/api/tasks/{task_id}/execute/')
		assert response.status_code == status.HTTP_200_OK
		
		# 3. Get task details
		response = api_client.get(f'/api/tasks/{task_id}/')
		assert response.status_code == status.HTTP_200_OK
		assert response.json()['status'] == 'pending'
		
		# 4. List tasks
		response = api_client.get('/api/tasks/')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['results']) >= 1
		
		# 5. Get task screenshots (empty initially)
		response = api_client.get(f'/api/tasks/{task_id}/screenshots/')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['screenshots']) == 0


class TestGovernanceAPI:
	@pytest.fixture(autouse=True)
	def setup_tasks(self, db, browser_session):
		Task.objects.create(session=browser_session, command='Task A', status='completed')
		Task.objects.create(session=browser_session, command='Task B', status='pending')

	def test_metrics_endpoint(self, api_client):
		response = api_client.get('/api/audit/metrics/')
		assert response.status_code == status.HTTP_200_OK
		data = response.json()
		assert 'total_tasks' in data

	def test_logs_endpoint(self, api_client):
		response = api_client.get('/api/audit/logs/')
		assert response.status_code == status.HTTP_200_OK

	@pytest.mark.asyncio
	async def test_pause_resume_workflow(self, browser_session, mock_agent_manager):
		"""Test pause/resume workflow."""
		# Create running task
		task = Task.objects.create(
			session=browser_session,
			command='Long running task',
			status='running'
		)
		
		async_client = AsyncClient()
		
		# 1. Pause task
		response = await async_client.post(f'/api/tasks/{task.id}/pause/')
		assert response.status_code == status.HTTP_200_OK
		
		# 2. Verify task paused
		task.refresh_from_db()
		assert task.status == 'paused'
		
		# 3. Resume task
		response = await async_client.post(f'/api/tasks/{task.id}/resume/')
		assert response.status_code == status.HTTP_200_OK
		
		# 4. Verify task resumed
		task.refresh_from_db()
		assert task.status == 'running'

	def test_chat_history_workflow(self, api_client, browser_session):
		"""Test chat history retrieval workflow."""
		# Create chat session and messages
		chat_session = ChatSession.objects.create(session=browser_session)
		task = Task.objects.create(
			session=browser_session,
			command='Test task',
			status='completed'
		)
		
		ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='user_command',
			content='User command'
		)
		ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='agent_response',
			content='Agent response'
		)
		
		# 1. List chat sessions
		response = api_client.get('/api/chat/sessions/')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['results']) == 1
		
		# 2. Get chat session with messages
		response = api_client.get(f'/api/chat/sessions/{chat_session.id}/')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['messages']) == 2
		
		# 3. Filter messages by task
		response = api_client.get(f'/api/chat/messages/?task_id={task.id}')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['results']) == 2

	def test_screenshot_retrieval_workflow(self, api_client, browser_session):
		"""Test screenshot retrieval workflow."""
		task = Task.objects.create(
			session=browser_session,
			command='Task with screenshots',
			status='completed'
		)
		
		screenshot1 = Screenshot.objects.create(
			task=task,
			step_number=1,
			file_path='/tmp/screenshot1.png',
			action_description='Step 1',
			url_at_capture='https://console.cloud.google.com'
		)
		screenshot2 = Screenshot.objects.create(
			task=task,
			step_number=2,
			file_path='/tmp/screenshot2.png',
			action_description='Step 2',
			url_at_capture='https://console.cloud.google.com'
		)
		
		# 1. List screenshots
		response = api_client.get('/api/screenshots/')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['results']) >= 2
		
		# 2. Filter by task
		response = api_client.get(f'/api/screenshots/?task_id={task.id}')
		assert response.status_code == status.HTTP_200_OK
		assert len(response.json()['results']) == 2
		
		# 3. Get screenshot metadata
		response = api_client.get(f'/api/screenshots/{screenshot1.id}/')
		assert response.status_code == status.HTTP_200_OK
		assert response.json()['step_number'] == 1
