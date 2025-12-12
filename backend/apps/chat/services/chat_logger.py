"""
Chat logger service for logging agent messages to database.
"""
import logging
from typing import Optional
from apps.chat.models import ChatSession, ChatMessage
from apps.sessions.models import BrowserSession
from apps.tasks.models import Task

logger = logging.getLogger(__name__)


class ChatLogger:
	"""
	Logs agent messages and events to the database as chat history.
	"""

	def __init__(self):
		self._current_chat_session: Optional[ChatSession] = None

	def get_or_create_chat_session(self, browser_session: BrowserSession) -> ChatSession:
		"""
		Get or create a chat session for the browser session.

		Args:
			browser_session: BrowserSession instance

		Returns:
			ChatSession instance
		"""
		if self._current_chat_session and self._current_chat_session.session == browser_session:
			return self._current_chat_session

		# Get or create chat session
		chat_session, created = ChatSession.objects.get_or_create(
			session=browser_session,
			defaults={}
		)

		self._current_chat_session = chat_session

		if created:
			logger.info(f"Created new chat session {chat_session.id}")

		return chat_session

	def log_user_command(
		self,
		browser_session: BrowserSession,
		task: Task,
		command: str
	) -> ChatMessage:
		"""
		Log a user command.

		Args:
			browser_session: BrowserSession instance
			task: Task instance
			command: User command text

		Returns:
			Created ChatMessage
		"""
		chat_session = self.get_or_create_chat_session(browser_session)

		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='user_command',
			content=command,
			metadata={}
		)

		logger.debug(f"Logged user command: {command[:50]}...")
		return message

	def log_agent_thinking(
		self,
		browser_session: BrowserSession,
		task: Optional[Task],
		thought: str
	) -> ChatMessage:
		"""
		Log agent thinking process.

		Args:
			browser_session: BrowserSession instance
			task: Task instance (optional)
			thought: Agent's thought

		Returns:
			Created ChatMessage
		"""
		chat_session = self.get_or_create_chat_session(browser_session)

		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='agent_thinking',
			content=thought,
			metadata={}
		)

		logger.debug(f"Logged agent thinking: {thought[:50]}...")
		return message

	def log_agent_action(
		self,
		browser_session: BrowserSession,
		task: Optional[Task],
		action: str,
		details: dict
	) -> ChatMessage:
		"""
		Log agent action.

		Args:
			browser_session: BrowserSession instance
			task: Task instance (optional)
			action: Action description
			details: Action details

		Returns:
			Created ChatMessage
		"""
		chat_session = self.get_or_create_chat_session(browser_session)

		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='agent_action',
			content=action,
			metadata=details
		)

		logger.debug(f"Logged agent action: {action}")
		return message

	def log_agent_response(
		self,
		browser_session: BrowserSession,
		task: Optional[Task],
		response: str
	) -> ChatMessage:
		"""
		Log agent response.

		Args:
			browser_session: BrowserSession instance
			task: Task instance (optional)
			response: Agent response

		Returns:
			Created ChatMessage
		"""
		chat_session = self.get_or_create_chat_session(browser_session)

		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='agent_response',
			content=response,
			metadata={}
		)

		logger.debug(f"Logged agent response: {response[:50]}...")
		return message

	def log_system_message(
		self,
		browser_session: BrowserSession,
		message_text: str,
		metadata: dict | None = None
	) -> ChatMessage:
		"""
		Log system message.

		Args:
			browser_session: BrowserSession instance
			message_text: System message
			metadata: Additional metadata

		Returns:
			Created ChatMessage
		"""
		chat_session = self.get_or_create_chat_session(browser_session)

		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=None,
			message_type='system',
			content=message_text,
			metadata=metadata or {}
		)

		logger.debug(f"Logged system message: {message_text[:50]}...")
		return message

	def log_error(
		self,
		browser_session: BrowserSession,
		task: Optional[Task],
		error_message: str,
		metadata: dict | None = None
	) -> ChatMessage:
		"""
		Log error message.

		Args:
			browser_session: BrowserSession instance
			task: Task instance (optional)
			error_message: Error message
			metadata: Additional metadata

		Returns:
			Created ChatMessage
		"""
		chat_session = self.get_or_create_chat_session(browser_session)

		message = ChatMessage.objects.create(
			chat_session=chat_session,
			task=task,
			message_type='error',
			content=error_message,
			metadata=metadata or {}
		)

		logger.error(f"Logged error: {error_message}")
		return message


# Singleton instance
chat_logger = ChatLogger()
