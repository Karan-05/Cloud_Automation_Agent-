"""
Task executor service for running automation tasks.
"""
import logging
import asyncio
import threading
from typing import Any, Optional
from django.conf import settings
from django.utils import timezone
from apps.tasks.models import Task
from apps.tasks.services.task_queue import task_queue
from apps.governance.services import audit_logger
from core.exceptions import TaskExecutionError

logger = logging.getLogger(__name__)


class TaskExecutor:
	"""
	Handles sequential task execution using browser-use Agent.
	"""

	def __init__(self):
		self._is_executing = False
		self._execution_task: Optional[asyncio.Task] = None
		self._execution_thread: Optional[threading.Thread] = None
		self._lock = threading.Lock()

	async def execute(self, task: Task) -> None:
		"""
		Main execution method for a task.

		Args:
			task: Task to execute
		"""
		try:
			logger.info(f"Starting execution of task {task.id}")

			if task.is_dry_run:
				logger.info("Skipping agent execution for dry-run task %s", task.id)
				self._initialize_metrics(task, mode='dry_run')
				self._record_dry_run_plan(task)
				task.mark_completed('Dry-run preview completed', force=True)
				self._finalize_metrics(task, success=True)
				audit_logger.log(
					event_type='task.dry_run',
					message=f"Dry-run completed for {task.id}",
					task=task,
					session=task.session,
					actor_role=task.created_by_role,
					metadata={'plan_steps': task.plan_steps},
				)
				return

			# Mark task as running
			task.mark_running()
			self._initialize_metrics(task)

			# Get agent manager
			from apps.agents.services.agent_manager import agent_manager

			# Execute task through agent manager
			result = await agent_manager.execute_task(task)

			# Handle completion
			if result.get('success'):
				if result.get('payload') is not None:
					task.result_payload = result['payload']
					task.save(update_fields=['result_payload'])
				task.mark_completed(result.get('summary', ''))
				self._finalize_metrics(task, success=True)
				audit_logger.log(
					event_type='task.completed',
					message=f"Task {task.id} completed",
					task=task,
					session=task.session,
					actor_role=task.created_by_role,
					metadata=result,
				)
				logger.info(f"Task {task.id} completed successfully")
			else:
				task.mark_failed(result.get('error', 'Unknown error'))
				self._finalize_metrics(task, success=False, error=result.get('error'))
				audit_logger.log(
					event_type='task.failed',
					message=f"Task {task.id} failed",
					task=task,
					session=task.session,
					actor_role=task.created_by_role,
					metadata=result,
				)
				logger.error(f"Task {task.id} failed: {result.get('error')}")

		except Exception as e:
			logger.error(f"Task execution error: {e}", exc_info=True)
			task.mark_failed(str(e), force=True)
			self._finalize_metrics(task, success=False, error=str(e))
			audit_logger.log(
				event_type='task.failed',
				message=f"Task {task.id} errored",
				task=task,
				session=task.session,
				actor_role=task.created_by_role,
				metadata={'error': str(e)},
			)
			raise TaskExecutionError(f"Task execution failed: {e}")

	def _initialize_metrics(self, task: Task, mode: str | None = None) -> None:
		"""
		Prime task metrics/action log before execution begins.
		"""
		start_ts = task.started_at or timezone.now()
		mode_value = mode or ('mock' if settings.AGENT_USE_MOCK else 'live')
		planned_steps = len(task.plan_steps or [])
		task.metrics = {
			'mode': mode_value,
			'steps_planned': planned_steps,
			'actions_total': max(planned_steps, 1),
			'actions_completed': 0,
			'screenshots_captured': 0,
			'resources_discovered': 0,
			'started_at': start_ts.isoformat(),
			'status': 'running',
			'task_type': task.task_type,
		}
		task.action_log = []
		task.save(update_fields=['metrics', 'action_log'])

	def _record_dry_run_plan(self, task: Task) -> None:
		"""
		Convert plan steps into a lightweight action log for dry-run previews.
		"""
		now = timezone.now().isoformat()
		steps = task.plan_steps or [task.command]
		action_log = []
		for index, step in enumerate(steps, start=1):
			action_log.append({
				'step': index,
				'title': f'Plan step {index}',
				'description': step,
				'category': 'plan',
				'status': 'completed',
				'started_at': now,
				'completed_at': now,
			})
		task.action_log = action_log
		metrics = task.metrics or {}
		metrics.update({
			'actions_total': len(action_log),
			'actions_completed': len(action_log),
			'screenshots_captured': 0,
		})
		task.metrics = metrics
		task.save(update_fields=['action_log', 'metrics'])

	def _finalize_metrics(self, task: Task, success: bool, error: str | None = None) -> None:
		"""
		Finalize metrics once execution completes.
		"""
		metrics = task.metrics or {}
		metrics['status'] = 'completed' if success else 'failed'
		if task.completed_at:
			metrics['completed_at'] = task.completed_at.isoformat()
		if task.started_at and task.completed_at:
			duration = (task.completed_at - task.started_at).total_seconds()
			metrics['duration_seconds'] = max(duration, 0)
		if error:
			metrics['error'] = error
		task.metrics = metrics
		task.save(update_fields=['metrics'])

	def setup_agent_hooks(self, agent) -> None:
		"""
		Attach event callbacks to agent for monitoring.

		Args:
			agent: Browser-use Agent instance
		"""
		# This will be implemented when we create the agent manager
		# The agent manager will handle event emission through the event emitter
		pass

	async def handle_completion(self, task: Task, result: dict) -> None:
		"""
		Process successful task completion.

		Args:
			task: Completed task
			result: Result dictionary from agent
		"""
		task.mark_completed(result.get('summary', ''))

		# Emit WebSocket event
		from apps.agents.services.event_emitter import event_emitter
		await event_emitter.emit_task_completed(task.id, result.get('summary', ''))

		logger.info(f"Task {task.id} completed: {result.get('summary', '')}")

	async def handle_failure(self, task: Task, error: Exception) -> None:
		"""
		Process task failure.

		Args:
			task: Failed task
			error: Exception that caused failure
		"""
		error_message = str(error)
		task.mark_failed(error_message)

		# Emit WebSocket event
		from apps.agents.services.event_emitter import event_emitter
		await event_emitter.emit_error(error_message, recoverable=False)

		logger.error(f"Task {task.id} failed: {error_message}")

	def is_executing(self) -> bool:
		"""
		Check if a task is currently being executed.

		Returns:
			True if executing
		"""
		return self._is_executing

	def start_execution(self, task: Task) -> None:
		"""
		Start executing a task asynchronously.

		Args:
			task: Task to execute
		"""
		with self._lock:
			if self._is_executing:
				logger.debug("Executor already running; skipping start request")
				return
			self._is_executing = True

		def runner(current_task: Task):
			try:
				asyncio.run(self.execute(current_task))
			except Exception as exc:
				logger.error(f"Background task crashed: {exc}", exc_info=True)
			finally:
				self._handle_completion_flow()

		thread = threading.Thread(target=runner, args=(task,), daemon=True)
		self._execution_thread = thread
		thread.start()

	def _handle_completion_flow(self) -> None:
		with self._lock:
			self._is_executing = False
			task_queue.clear_current_task()
		next_task = task_queue.dequeue()
		if next_task:
			self.start_execution(next_task)


# Singleton instance
task_executor = TaskExecutor()
