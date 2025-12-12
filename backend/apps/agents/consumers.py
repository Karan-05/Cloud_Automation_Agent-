"""
WebSocket consumers for real-time agent communication.
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from apps.agents.services.agent_manager import agent_manager
from apps.agents.services.event_emitter import event_emitter
from apps.tasks.models import Task
from apps.tasks.services.task_queue import task_queue
from apps.tasks.services.task_executor import task_executor
from apps.sessions.models import BrowserSession

logger = logging.getLogger(__name__)


class AgentConsumer(AsyncWebsocketConsumer):
	"""
	WebSocket consumer for real-time agent communication.
	Handles control commands and broadcasts agent events.
	"""

	async def connect(self):
		"""Handle WebSocket connection."""
		self.group_name = 'agent_updates'

		# Join group
		await self.channel_layer.group_add(
			self.group_name,
			self.channel_name
		)

		await self.accept()
		logger.info(f"WebSocket connected: {self.channel_name}")

	async def disconnect(self, close_code):
		"""Handle WebSocket disconnection."""
		# Leave group
		await self.channel_layer.group_discard(
			self.group_name,
			self.channel_name
		)

		logger.info(f"WebSocket disconnected: {self.channel_name}")

	async def receive(self, text_data):
		"""
		Handle incoming WebSocket messages.

		Message format:
		{
			"type": "message_type",
			"payload": {...}
		}
		"""
		try:
			data = json.loads(text_data)
			message_type = data.get('type')
			payload = data.get('payload', {})

			logger.debug(f"Received message: {message_type}")

			# Route message by type
			if message_type == 'task.submit':
				await self.handle_task_submit(payload)
			elif message_type == 'agent.pause':
				await self.handle_agent_pause()
			elif message_type == 'agent.resume':
				await self.handle_agent_resume()
			elif message_type == 'user.click':
				await self.handle_user_click(payload)
			elif message_type == 'session.confirm_login':
				await self.handle_confirm_login()
			else:
				logger.warning(f"Unknown message type: {message_type}")

		except json.JSONDecodeError as e:
			logger.error(f"Invalid JSON received: {e}")
			await self.send_error("Invalid JSON format")
		except Exception as e:
			logger.error(f"Error handling message: {e}", exc_info=True)
			await self.send_error(str(e))

	async def handle_task_submit(self, payload: dict):
		"""
		Handle task submission from client.

		Payload:
		{
			"command": "task command"
		}
		"""
		try:
			command = payload.get('command')
			if not command:
				await self.send_error("Command is required")
				return

			# Get active session
			session = await self.get_active_session()
			if not session:
				await self.send_error("No active session")
				return

			# Create task
			task = await Task.objects.acreate(
				session=session,
				command=command,
				status='pending'
			)

			# Add to queue
			task_queue.enqueue(task)

			# Start execution if not already running
			if not task_executor.is_executing():
				next_task = task_queue.dequeue()
				if next_task:
					task_executor.start_execution(next_task)

			await self.send_success({
				'message': 'Task submitted',
				'task_id': str(task.id)
			})

		except Exception as e:
			logger.error(f"Failed to submit task: {e}", exc_info=True)
			await self.send_error(str(e))

	async def handle_agent_pause(self):
		"""Handle agent pause request."""
		try:
			await agent_manager.pause_execution()
			await self.send_success({'message': 'Agent paused'})
		except Exception as e:
			await self.send_error(str(e))

	async def handle_agent_resume(self):
		"""Handle agent resume request."""
		try:
			await agent_manager.resume_execution()
			await self.send_success({'message': 'Agent resumed'})
		except Exception as e:
			await self.send_error(str(e))

	async def handle_user_click(self, payload: dict):
		"""
		Handle user click event from frontend.

		Payload:
		{
			"x": 100,
			"y": 200
		}
		"""
		try:
			x = payload.get('x')
			y = payload.get('y')

			if x is None or y is None:
				await self.send_error("x and y coordinates required")
				return

			from apps.agents.services.browser_controller import browser_controller
			await browser_controller.inject_user_click(x, y)

		except Exception as e:
			logger.error(f"Failed to handle click: {e}")
			await self.send_error(str(e))

	async def handle_confirm_login(self):
		"""Handle login confirmation from user."""
		try:
			session = await self.get_active_session()
			if not session:
				await self.send_error("No active session")
				return

			# Mark as logged in
			session.gcp_logged_in = True
			await session.asave()

			# Save cookies
			cookies = await agent_manager.get_browser_cookies()
			if cookies:
				from apps.sessions.services.cookie_manager import cookie_manager
				cookie_path = cookie_manager.save_cookies(cookies, str(session.id))
				session.cookies_path = cookie_path
				await session.asave()

			# Emit login complete event
			await event_emitter.emit_login_complete()

			await self.send_success({'message': 'Login confirmed'})

		except Exception as e:
			logger.error(f"Failed to confirm login: {e}", exc_info=True)
			await self.send_error(str(e))

	async def agent_event(self, event):
		"""
		Handle agent events from group.
		Forward to WebSocket client.
		"""
		# Extract event data
		event_type = event.get('event_type')
		payload = event.get('payload')
		timestamp = event.get('timestamp')

		# Send to client
		await self.send(text_data=json.dumps({
			'type': event_type,
			'payload': payload,
			'timestamp': timestamp,
		}))

	async def send_success(self, data: dict):
		"""Send success response to client."""
		await self.send(text_data=json.dumps({
			'type': 'success',
			'payload': data,
		}))

	async def send_error(self, error: str):
		"""Send error response to client."""
		await self.send(text_data=json.dumps({
			'type': 'error',
			'payload': {
				'error': error
			},
		}))

	@staticmethod
	async def get_active_session():
		"""Get active browser session."""
		return await BrowserSession.objects.filter(is_active=True).afirst()
