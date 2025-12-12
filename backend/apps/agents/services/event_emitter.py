"""
Event emitter service for bridging agent events to WebSocket consumers.
"""
import logging
import asyncio
from datetime import datetime
from typing import Any
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

logger = logging.getLogger(__name__)


class EventEmitter:
	"""
	Bridges browser-use agent events to WebSocket consumers.
	Transforms agent events into WebSocket messages.
	"""

	def __init__(self):
		self.channel_layer = get_channel_layer()
		self.group_name = 'agent_updates'

	async def _send_to_group(self, event_type: str, payload: dict[str, Any]) -> None:
		"""
		Send event to WebSocket group.

		Args:
			event_type: Type of event
			payload: Event payload
		"""
		if not self.channel_layer:
			logger.warning("Channel layer not configured, skipping event emission")
			return

		message = {
			'type': 'agent_event',
			'event_type': event_type,
			'payload': payload,
			'timestamp': datetime.utcnow().isoformat() + 'Z',
		}

		await self.channel_layer.group_send(self.group_name, message)
		logger.debug(f"Emitted event: {event_type}")

	def send_to_group_sync(self, event_type: str, payload: dict[str, Any]) -> None:
		"""
		Synchronous wrapper for sending to group.

		Args:
			event_type: Type of event
			payload: Event payload
		"""
		async_to_sync(self._send_to_group)(event_type, payload)

	async def emit_thinking(self, thought: str) -> None:
		"""
		Emit agent thinking event.

		Args:
			thought: Agent's thought process
		"""
		await self._send_to_group('agent.thinking', {
			'thought': thought,
		})

	async def emit_action(self, action: str, target: str, details: dict[str, Any]) -> None:
		"""
		Emit agent action event.

		Args:
			action: Action name
			target: Action target
			details: Action details
		"""
		await self._send_to_group('agent.action', {
			'action': action,
			'target': target,
			'details': details,
		})

	async def emit_action_result(self, success: bool, result: str) -> None:
		"""
		Emit action result event.

		Args:
			success: Whether action succeeded
			result: Result description
		"""
		await self._send_to_group('agent.action_result', {
			'success': success,
			'result': result,
		})

	async def emit_navigation(self, url: str, title: str = '') -> None:
		"""
		Emit browser navigation event.

		Args:
			url: Navigated URL
			title: Page title
		"""
		await self._send_to_group('agent.navigation', {
			'url': url,
			'title': title,
		})

	async def emit_error(self, error: str, recoverable: bool = True) -> None:
		"""
		Emit error event.

		Args:
			error: Error message
			recoverable: Whether error is recoverable
		"""
		await self._send_to_group('agent.error', {
			'error': error,
			'recoverable': recoverable,
		})

	async def emit_status_change(self, status: str, task_id: str | None = None) -> None:
		"""
		Emit agent status change event.

		Args:
			status: New status
			task_id: Current task ID
		"""
		await self._send_to_group('agent.status_change', {
			'status': status,
			'task_id': task_id,
		})

	async def emit_task_started(self, task_id: str, command: str) -> None:
		"""
		Emit task started event.

		Args:
			task_id: Task ID
			command: Task command
		"""
		await self._send_to_group('task.started', {
			'task_id': task_id,
			'command': command,
		})

	async def emit_task_completed(self, task_id: str, summary: str) -> None:
		"""
		Emit task completed event.

		Args:
			task_id: Task ID
			summary: Task summary
		"""
		await self._send_to_group('task.completed', {
			'task_id': task_id,
			'success': True,
			'summary': summary,
		})

	async def emit_task_paused(self, task_id: str) -> None:
		"""
		Emit task paused event.

		Args:
			task_id: Task ID
		"""
		await self._send_to_group('task.paused', {
			'task_id': task_id,
		})

	async def emit_task_resumed(self, task_id: str) -> None:
		"""
		Emit task resumed event.

		Args:
			task_id: Task ID
		"""
		await self._send_to_group('task.resumed', {
			'task_id': task_id,
		})

	async def emit_screenshot_captured(self, screenshot_id: str, url: str) -> None:
		"""
		Emit screenshot captured event.

		Args:
			screenshot_id: Screenshot ID
			url: Screenshot URL
		"""
		await self._send_to_group('screenshot.captured', {
			'screenshot_id': screenshot_id,
			'url': url,
		})

	async def emit_browser_ready(self, cdp_port: int, ws_endpoint: str) -> None:
		"""
		Emit browser ready event.

		Args:
			cdp_port: CDP port number
			ws_endpoint: WebSocket endpoint
		"""
		await self._send_to_group('browser.ready', {
			'cdp_port': cdp_port,
			'ws_endpoint': ws_endpoint,
		})

	async def emit_login_required(self, message: str) -> None:
		"""
		Emit login required event.

		Args:
			message: Login message
		"""
		await self._send_to_group('session.login_required', {
			'message': message,
		})

	async def emit_login_complete(self) -> None:
		"""Emit login complete event."""
		await self._send_to_group('session.login_complete', {})


# Singleton instance
event_emitter = EventEmitter()
