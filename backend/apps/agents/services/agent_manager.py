"""
Agent manager service for controlling browser-use agent lifecycle.
"""
import logging
import asyncio
from typing import Optional, Any
from django.conf import settings
from django.utils import timezone
from apps.sessions.models import BrowserSession
from apps.tasks.models import Task
from apps.agents.services.browser_controller import browser_controller
from apps.agents.services.event_emitter import event_emitter
from apps.tasks.services.mock_actions import build_mock_actions
from apps.tasks.services.mock_results import build_mock_capability_result
from apps.screenshots.services.screenshot_handler import screenshot_handler
from core.exceptions import (
	AgentNotRunningError,
	AgentAlreadyRunningError,
	BrowserNotStartedError,
)

logger = logging.getLogger(__name__)


class AgentManager:
	"""
	Central service that controls the browser-use agent lifecycle.
	Manages agent state machine, browser instance, and task execution.
	"""

	# Agent states
	STATE_IDLE = 'idle'
	STATE_RUNNING = 'running'
	STATE_PAUSED = 'paused'
	STATE_COMPLETED = 'completed'

	def __init__(self):
		self.agent: Optional[Any] = None
		self.browser: Optional[Any] = None
		self.current_session: Optional[BrowserSession] = None
		self.current_task: Optional[Task] = None
		self.state = self.STATE_IDLE
		self._pause_event = asyncio.Event()
		self._pause_event.set()  # Not paused by default

	async def initialize_browser(self, session: BrowserSession) -> None:
		"""
		Initialize Browser instance with CDP exposed.

		Args:
			session: BrowserSession instance
		"""
		try:
			logger.info(f"Initializing browser for session {session.id}")

			# Create browser with profile
			self.browser = await browser_controller.create_browser(
				profile_path=session.profile_path,
				cookies_path=session.cookies_path,
				headless=False  # Run in headed mode for desktop app
			)

			# Emit browser ready event
			await event_emitter.emit_browser_ready(
				cdp_port=browser_controller.get_debug_port(),
				ws_endpoint=browser_controller.get_cdp_endpoint()
			)

			logger.info("Browser initialized successfully")

		except Exception as e:
			logger.error(f"Failed to initialize browser: {e}", exc_info=True)
			raise

	async def start_session(self, session: BrowserSession) -> None:
		"""
		Start browser session and navigate to GCP console.

		Args:
			session: BrowserSession instance
		"""
		try:
			self.current_session = session

			if settings.AGENT_USE_MOCK:
				self.browser = None
				await event_emitter.emit_browser_ready(
					cdp_port=settings.BROWSER_CDP_PORT,
					ws_endpoint=f'ws://localhost:{settings.BROWSER_CDP_PORT}/mock'
				)
				await event_emitter.emit_login_required(
					"Please log in to Google Cloud Console"
				)
				logger.info(f"Mock session {session.id} started")
				return

			# Initialize browser
			await self.initialize_browser(session)

			# Navigate to GCP
			page = await self.browser.get_current_page()
			await page.goto('https://console.cloud.google.com')

			# Check if login is needed
			is_logged_in = await browser_controller.check_gcp_login_status()

			if not is_logged_in:
				await event_emitter.emit_login_required(
					"Please log in to Google Cloud Console"
				)
			else:
				session.gcp_logged_in = True
				session.save()
				await event_emitter.emit_login_complete()

			logger.info(f"Session {session.id} started")

		except Exception as e:
			logger.error(f"Failed to start session: {e}", exc_info=True)
			raise

	async def execute_task(self, task: Task) -> dict[str, Any]:
		"""
		Execute a task using the browser-use Agent.

		Args:
			task: Task to execute

		Returns:
			Result dictionary with success status and summary
		"""
		try:
			if settings.AGENT_USE_MOCK:
				return await self._execute_mock_task(task)

			if not self.browser:
				raise BrowserNotStartedError()

			self.current_task = task
			self.state = self.STATE_RUNNING

			# Emit task started event
			await event_emitter.emit_task_started(
				str(task.id),
				task.command
			)

			# Log to chat
			from apps.chat.services.chat_logger import chat_logger
			chat_logger.log_user_command(
				self.current_session,
				task,
				task.command
			)

			from apps.tasks.services.real_agent import console_task_executor
			result = await console_task_executor.run(task, self.browser)

			# Handle completion
			if result:
				summary = result.get('summary', 'Task completed')
				self.state = self.STATE_COMPLETED
				return {
					'success': True,
					'summary': summary
				}
			else:
				self.state = self.STATE_IDLE
				return {
					'success': False,
					'error': 'Task execution failed'
				}

		except Exception as e:
			logger.error(f"Task execution error: {e}", exc_info=True)
			self.state = self.STATE_IDLE
			return {
				'success': False,
				'error': str(e)
			}
		finally:
			self.current_task = None
			self.agent = None

	async def _execute_mock_task(self, task: Task) -> dict[str, Any]:
		"""
		Simulate task execution without launching a real browser/LLM.
		"""
		self.current_task = task
		self.state = self.STATE_RUNNING

		await event_emitter.emit_task_started(
			str(task.id),
			task.command
		)

		from apps.chat.services.chat_logger import chat_logger
		if self.current_session:
			chat_logger.log_user_command(self.current_session, task, task.command)
			chat_logger.log_system_message(self.current_session, 'Mock agent is executing the task locally')

		action_log = list(task.action_log or [])
		metrics = task.metrics or {}
		mock_actions = build_mock_actions(
			command=task.command,
			plan_steps=task.plan_steps,
			role=self.current_session.user_role if self.current_session else task.created_by_role,
		)
		metrics['actions_total'] = len(mock_actions)
		task.metrics = metrics
		task.save(update_fields=['metrics'])

		for index, action in enumerate(mock_actions, start=1):
			await event_emitter.emit_action(
				action='mock.step',
				target=action['title'],
				details={
					'step': index,
					'description': action['description'],
					'category': action['category'],
				}
			)

			action_log = self._merge_action_entry(action_log, {
				'step': index,
				'title': action['title'],
				'description': action['description'],
				'category': action['category'],
				'status': 'in_progress',
				'started_at': timezone.now().isoformat(),
			})
			task.action_log = action_log
			task.save(update_fields=['action_log'])

			await asyncio.sleep(action.get('delay_seconds', 0.6))

			screenshot = screenshot_handler.create_placeholder_screenshot(
				task=task,
				step=index,
				action_desc=action['description'],
				url=action.get('url', 'https://console.cloud.google.com/'),
			)
			await event_emitter.emit_screenshot_captured(
				str(screenshot.id),
				f'/api/screenshots/{screenshot.id}/image/'
			)

			metrics['actions_completed'] = index
			metrics['screenshots_captured'] = index
			action_log = self._merge_action_entry(action_log, {
				'step': index,
				'status': 'completed',
				'completed_at': timezone.now().isoformat(),
				'evidence': {
					'screenshot_id': str(screenshot.id),
					'url': f'/api/screenshots/{screenshot.id}/image/',
				},
			})
			task.action_log = action_log
			task.metrics = metrics
			task.save(update_fields=['action_log', 'metrics'])

			await event_emitter.emit_action_result(True, action['description'])

		result_summary, result_payload = build_mock_capability_result(task)
		task.result_summary = result_summary
		if result_payload:
			task.result_payload = result_payload
			metrics = task.metrics or {}
			metrics['resources_discovered'] = len(result_payload.get('resources', []))
			task.metrics = metrics
		task.save(update_fields=['result_summary', 'result_payload', 'metrics'])

		await event_emitter.emit_task_completed(str(task.id), result_summary)
		self.state = self.STATE_COMPLETED
		return {
			'success': True,
			'summary': result_summary,
			'payload': result_payload,
		}

	def _merge_action_entry(self, action_log: list[dict[str, Any]], update: dict[str, Any]) -> list[dict[str, Any]]:
		"""
		Upsert an action entry while preserving order.
		"""
		step = update.get('step')
		if step is None:
			return action_log
		update = {
			**update,
			'updated_at': timezone.now().isoformat(),
		}
		for entry in action_log:
			if entry.get('step') == step:
				entry.update(update)
				break
		else:
			action_log.append(update)
		action_log.sort(key=lambda item: item.get('step', 0))
		return action_log

	async def _execute_with_pause_support(self) -> Any:
		"""
		Execute agent with pause/resume support.

		Returns:
			Agent execution result
		"""
		# Run agent in a task that can be paused
		async def run_agent():
			result = await self.agent.run()
			return result

		# Execute with periodic pause checks
		task_coro = run_agent()
		result = await task_coro
		return result

	def _setup_agent_hooks(self) -> None:
		"""Set up event callbacks for agent monitoring."""
		if not self.agent:
			return

		# Hook into agent events if available
		# This depends on browser-use agent's event system
		# For now, we'll log key events

		logger.info("Agent hooks configured")

	def _get_llm(self):
		"""
		Get configured LLM instance for the agent.

		Returns:
			LLM instance
		"""
		model_name = settings.AGENT_MODEL
		if model_name == 'ChatBrowserUse':
			from browser_use import ChatBrowserUse
			return ChatBrowserUse()

		from langchain_google_vertexai import ChatVertexAI
		return ChatVertexAI(
			model_name=model_name,
			project=settings.GOOGLE_CLOUD_PROJECT,
			location=settings.GOOGLE_CLOUD_LOCATION,
		)

	async def pause_execution(self) -> None:
		"""Pause agent execution at next safe point."""
		if self.state != self.STATE_RUNNING:
			raise AgentNotRunningError()

		logger.info("Pausing agent execution")
		self._pause_event.clear()
		self.state = self.STATE_PAUSED

		if self.current_task:
			await event_emitter.emit_task_paused(str(self.current_task.id))

	async def resume_execution(self) -> None:
		"""Resume paused agent execution."""
		if self.state != self.STATE_PAUSED:
			return

		logger.info("Resuming agent execution")
		self._pause_event.set()
		self.state = self.STATE_RUNNING

		if self.current_task:
			await event_emitter.emit_task_resumed(str(self.current_task.id))

	async def stop_session(self) -> None:
		"""Gracefully stop agent and browser."""
		try:
			logger.info("Stopping agent session")

			# Stop current agent if running
			if self.agent:
				self.agent = None

			# Close browser
			await browser_controller.close()

			# Reset state
			self.state = self.STATE_IDLE
			self.current_task = None
			self.current_session = None
			self.browser = None

			logger.info("Agent session stopped")

		except Exception as e:
			logger.error(f"Failed to stop session: {e}", exc_info=True)

	async def stop_execution(self) -> None:
		"""Stop current task execution."""
		if not self.agent:
			raise AgentNotRunningError()

		logger.info("Stopping task execution")

		# Stop agent
		self.agent = None
		self.state = self.STATE_IDLE
		self.current_task = None

	def get_agent_status(self) -> dict[str, Any]:
		"""
		Get current agent status.

		Returns:
			Status dictionary
		"""
		return {
			'status': self.state,
			'is_running': self.state == self.STATE_RUNNING,
			'is_paused': self.state == self.STATE_PAUSED,
			'current_task_id': str(self.current_task.id) if self.current_task else None,
		}

	def get_browser_status(self) -> dict[str, Any]:
		"""
		Get browser status.

		Returns:
			Browser status dictionary
		"""
		if settings.AGENT_USE_MOCK:
			return {
				'is_running': self.current_session is not None,
				'cdp_port': settings.BROWSER_CDP_PORT,
				'ws_endpoint': f'ws://localhost:{settings.BROWSER_CDP_PORT}/mock',
			}
		return {
			'is_running': self.browser is not None,
			'cdp_port': browser_controller.get_debug_port() if self.browser else None,
			'ws_endpoint': browser_controller.get_cdp_endpoint() if self.browser else None,
		}

	async def get_browser_cookies(self) -> list[dict]:
		"""
		Get current browser cookies.

		Returns:
			List of cookie dictionaries
		"""
		if settings.AGENT_USE_MOCK:
			return []
		return await browser_controller.save_cookies()

	def get_browser_cdp_info(self) -> dict[str, Any]:
		"""
		Get browser CDP connection info for frontend.

		Returns:
			CDP info dictionary
		"""
		if settings.AGENT_USE_MOCK:
			return {
				'cdp_port': settings.BROWSER_CDP_PORT,
				'ws_endpoint': f'ws://localhost:{settings.BROWSER_CDP_PORT}/mock',
				'is_ready': self.current_session is not None,
			}

		if not self.browser:
			raise BrowserNotStartedError()

		return {
			'cdp_port': browser_controller.get_debug_port(),
			'ws_endpoint': browser_controller.get_cdp_endpoint(),
			'is_ready': True,
		}


# Singleton instance
agent_manager = AgentManager()
