"""
Real agent executor that follows planner steps using the Browser-Use browser.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any
from django.utils import timezone
from django.conf import settings
from apps.screenshots.services.screenshot_handler import screenshot_handler
from apps.governance.services import secret_manager
from apps.tasks.models import Task
from apps.agents.services.event_emitter import event_emitter
from .models import (
	ActionResult,
	ExecutionResult,
	PlanStep,
	PlanTaskParameters,
	CapabilityType,
	TaskPlan,
)
from .capability_service import capability_service, CapabilityExecutionError

logger = logging.getLogger(__name__)


class ActionLogRecorder:
	"""Utility for recording structured action log entries on the Task model."""

	def __init__(self, task: Task):
		self.task = task
		self.log = list(task.action_log or [])

	def start(self, step_index: int, step: PlanStep) -> None:
		entry = {
			'step': step_index,
			'title': step.title,
			'description': step.description,
			'category': 'plan',
			'status': 'in_progress',
			'started_at': timezone.now().isoformat(),
			'updated_at': timezone.now().isoformat(),
		}
		self._upsert(step_index, entry)

	def complete(self, step_index: int, screenshot_id: str | None = None, metadata: dict[str, Any] | None = None) -> None:
		entry = {
			'step': step_index,
			'status': 'completed',
			'completed_at': timezone.now().isoformat(),
			'updated_at': timezone.now().isoformat(),
		}
		if screenshot_id:
			entry['evidence'] = {
				'screenshot_id': screenshot_id,
				'url': f'/api/screenshots/{screenshot_id}/image/',
			}
		if metadata:
			entry['metadata'] = self._sanitize(metadata)
		self._upsert(step_index, entry)

	def fail(self, step_index: int, error: str) -> None:
		entry = {
			'step': step_index,
			'status': 'failed',
			'completed_at': timezone.now().isoformat(),
			'updated_at': timezone.now().isoformat(),
			'error': error,
		}
		self._upsert(step_index, entry)

	def _upsert(self, step: int, data: dict[str, Any]) -> None:
		for entry in self.log:
			if entry.get('step') == step:
				entry.update(data)
				break
		else:
			self.log.append(data)
		self.log.sort(key=lambda item: item.get('step', 0))
		self.task.action_log = self.log
		self.task.save(update_fields=['action_log'])

	def _sanitize(self, metadata: dict[str, Any]) -> dict[str, Any]:
		return {key: secret_manager.redact_text(str(value)) for key, value in metadata.items()}


class ConsoleTaskExecutor:
	"""Executes planned actions when AGENT_USE_MOCK is disabled."""

	def __init__(self):
		self._lock = asyncio.Lock()

	async def run(self, task: Task, browser) -> dict[str, Any]:
		if not task.is_supported:
			message = task.unsupported_reason or 'Task not supported.'
			logger.warning("Task %s unsupported: %s", task.id, message)
			return {'success': False, 'error': message}

		if not task.plan_context:
			return {'success': False, 'error': 'Missing plan context for execution'}

		try:
			plan = TaskPlan.model_validate(task.plan_context)
		except Exception as exc:
			logger.error("Invalid plan context for task %s: %s", task.id, exc)
			return {'success': False, 'error': 'Plan validation failed'}

		page = await browser.get_current_page()
		recorder = ActionLogRecorder(task)
		actions: list[ActionResult] = []
		metrics = task.metrics or {}
		step_count = len(plan.steps)
		metrics['actions_total'] = max(step_count, 1)
		task.metrics = metrics
		task.save(update_fields=['metrics'])

		result_payload: dict[str, Any] | None = None
		result_summary: str | None = None

		for index, step in enumerate(plan.steps, start=1):
			recorder.start(index, step)
			await event_emitter.emit_action(
				action=f'plan.{step.action}',
				target=step.title,
				details={'description': step.description},
			)
			try:
				step_metadata = await self._execute_step(page, step, plan.task_type, plan.parameters.model_dump())
				if not isinstance(step_metadata, dict):
					step_metadata = {}
				if step_metadata.get('result_payload'):
					result_payload = step_metadata['result_payload']
				if step_metadata.get('result_summary'):
					result_summary = step_metadata['result_summary']
				step_metrics = step_metadata.get('metrics')
				if isinstance(step_metrics, dict):
					metrics.update(step_metrics)
				action_metadata = step_metadata.get('action_metadata')
				if action_metadata is None:
					action_metadata = {
						key: value for key, value in step_metadata.items()
						if key not in {'result_payload', 'result_summary', 'metrics'}
					}
				screenshot_id = None
				if step.capture:
					screenshot = await screenshot_handler.capture(
						task=task,
						step=index,
						action_desc=step.description,
						browser_page=page,
						url=page.url,
					)
					screenshot_id = str(screenshot.id)
					await event_emitter.emit_screenshot_captured(screenshot_id, f'/api/screenshots/{screenshot_id}/image/')

				recorder.complete(index, screenshot_id=screenshot_id, metadata=action_metadata)
				actions.append(ActionResult(
					step=index,
					title=step.title,
					status='completed',
					message='Completed',
					metadata={k: secret_manager.redact_text(str(v)) for k, v in (action_metadata or {}).items()},
					screenshot_id=screenshot_id,
				))
				metrics['actions_completed'] = index
				if screenshot_id:
					metrics['screenshots_captured'] = metrics.get('screenshots_captured', 0) + 1
				task.metrics = metrics
				task.save(update_fields=['metrics'])
				await event_emitter.emit_action_result(True, f"{step.title} completed")
			except Exception as exc:
				error_message = str(exc)
				logger.error("Failed step %s for task %s: %s", step.step_id, task.id, error_message, exc_info=True)
				recorder.fail(index, error_message)
				await event_emitter.emit_action_result(False, error_message)
				return {'success': False, 'error': error_message, 'actions': [action.model_dump() for action in actions]}

		summary = result_summary or f"Executed {plan.task_type} task successfully."
		response = {
			'success': True,
			'summary': summary,
			'actions': [action.model_dump() for action in actions],
		}
		if result_payload is not None:
			response['payload'] = result_payload
		return response

	async def _execute_step(self, page, step: PlanStep, task_type: CapabilityType | None, parameters: dict[str, Any]) -> dict[str, Any]:
		action = step.action
		if action == 'navigate':
			if step.url:
				await page.goto(step.url)
			return {'action_metadata': {'url': step.url}}

		if action == 'wait_table':
			await page.wait_for_selector(step.metadata.get('selector', 'table'), timeout=10000)
			return {}

		if action == 'extract_table':
			selector = step.metadata.get('selector', 'table')
			rows = await self._extract_table_rows(page, selector)
			return {'action_metadata': {'rows_preview': rows[:5]}}

		if action == 'check_api':
			state = await self._detect_bigquery_api_state(page)
			return {'action_metadata': {'state': state}}

		if action == 'gcp_api':
			if not task_type:
				raise CapabilityExecutionError('Planner did not assign a capability to this task.')
			params = PlanTaskParameters.model_validate(parameters or {})
			result = await capability_service.execute(task_type, params)
			resources = result.payload.get('resources') or []
			return {
				'result_payload': result.payload,
				'result_summary': result.summary,
				'metrics': {
					'resources_discovered': len(resources),
				},
				'action_metadata': {
					'resources_found': len(resources),
				},
			}

		if action == 'capture':
			return {}

		logger.warning("Unknown action type %s for step %s", action, step.step_id)
		return {}

	async def _extract_table_rows(self, page, selector: str) -> list[str]:
		try:
			rows = await page.eval_on_selector_all(
				selector,
				"""(elements) => elements.map(el => el.innerText).filter(Boolean).slice(0, 10)""",
			)
			return [secret_manager.redact_text(row) for row in rows]
		except Exception as exc:
			logger.warning("Failed to extract rows for selector %s: %s", selector, exc)
			return []

	async def _detect_bigquery_api_state(self, page) -> str:
		try:
			state_text = await page.inner_text('text=API enabled', timeout=5000)
			if state_text:
				return 'enabled'
		except Exception:
			logger.debug("API enabled text not found")
		try:
			state_text = await page.inner_text('text=Enable API', timeout=5000)
			if state_text:
				return 'disabled'
		except Exception:
			logger.debug("API disabled text not found")
		return 'unknown'


console_task_executor = ConsoleTaskExecutor()
