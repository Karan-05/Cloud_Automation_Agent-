"""
Custom exception classes for Cloud Console Manager backend.
"""
from rest_framework.exceptions import APIException
from rest_framework import status


class BaseAppException(APIException):
	"""Base exception for all app exceptions."""
	status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
	default_detail = 'An error occurred.'
	default_code = 'error'

	def __init__(self, detail=None, code=None):
		if detail is None:
			detail = self.default_detail
		if code is None:
			code = self.default_code
		super().__init__(detail, code)


# Agent Exceptions
class AgentException(BaseAppException):
	"""Base exception for agent-related errors."""
	default_code = 'agent_error'


class AgentNotRunningError(AgentException):
	"""Agent is not currently running."""
	status_code = status.HTTP_409_CONFLICT
	default_detail = 'No agent is currently running.'
	default_code = 'agent_not_running'


class AgentAlreadyRunningError(AgentException):
	"""Agent is already running."""
	status_code = status.HTTP_409_CONFLICT
	default_detail = 'An agent is already running.'
	default_code = 'agent_already_running'


class AgentPausedError(AgentException):
	"""Agent is currently paused."""
	status_code = status.HTTP_409_CONFLICT
	default_detail = 'Agent is currently paused.'
	default_code = 'agent_paused'


class AgentTimeoutError(AgentException):
	"""Agent operation timed out."""
	status_code = status.HTTP_408_REQUEST_TIMEOUT
	default_detail = 'Agent operation timed out.'
	default_code = 'agent_timeout'


# Browser Exceptions
class BrowserException(BaseAppException):
	"""Base exception for browser-related errors."""
	default_code = 'browser_error'


class BrowserConnectionError(BrowserException):
	"""Failed to connect to browser."""
	status_code = status.HTTP_503_SERVICE_UNAVAILABLE
	default_detail = 'Failed to connect to browser.'
	default_code = 'browser_connection_error'


class BrowserNotStartedError(BrowserException):
	"""Browser has not been started."""
	status_code = status.HTTP_409_CONFLICT
	default_detail = 'Browser has not been started.'
	default_code = 'browser_not_started'


class BrowserCDPError(BrowserException):
	"""CDP connection error."""
	status_code = status.HTTP_503_SERVICE_UNAVAILABLE
	default_detail = 'Chrome DevTools Protocol connection error.'
	default_code = 'browser_cdp_error'


# Task Exceptions
class TaskException(BaseAppException):
	"""Base exception for task-related errors."""
	default_code = 'task_error'


class TaskNotFoundError(TaskException):
	"""Task not found."""
	status_code = status.HTTP_404_NOT_FOUND
	default_detail = 'Task not found.'
	default_code = 'task_not_found'


class TaskAlreadyCompletedError(TaskException):
	"""Task has already been completed."""
	status_code = status.HTTP_409_CONFLICT
	default_detail = 'Task has already been completed.'
	default_code = 'task_already_completed'


class TaskExecutionError(TaskException):
	"""Error during task execution."""
	status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
	default_detail = 'Error occurred during task execution.'
	default_code = 'task_execution_error'


# Session Exceptions
class SessionException(BaseAppException):
	"""Base exception for session-related errors."""
	default_code = 'session_error'


class SessionNotFoundError(SessionException):
	"""Session not found."""
	status_code = status.HTTP_404_NOT_FOUND
	default_detail = 'Session not found.'
	default_code = 'session_not_found'


class NoActiveSessionError(SessionException):
	"""No active session exists."""
	status_code = status.HTTP_409_CONFLICT
	default_detail = 'No active session exists.'
	default_code = 'no_active_session'


class CookieLoadError(SessionException):
	"""Error loading cookies."""
	status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
	default_detail = 'Failed to load cookies.'
	default_code = 'cookie_load_error'
