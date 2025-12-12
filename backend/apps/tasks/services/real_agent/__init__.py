"""Utilities for planning and executing real Cloud Console automations."""

from .models import (
	PlanStep,
	PlanTaskParameters,
	CapabilityType,
	TaskPlan,
	ActionResult,
	ExecutionResult,
)
from .planner import TaskPlanner, plan_task

__all__ = [
	'PlanStep',
	'PlanTaskParameters',
	'CapabilityType',
	'TaskPlan',
	'ActionResult',
	'ExecutionResult',
	'TaskPlanner',
	'plan_task',
	'ConsoleTaskExecutor',
	'console_task_executor',
]


def __getattr__(name):
	if name in {'ConsoleTaskExecutor', 'console_task_executor'}:
		from .executor import ConsoleTaskExecutor, console_task_executor
		globals()['ConsoleTaskExecutor'] = ConsoleTaskExecutor
		globals()['console_task_executor'] = console_task_executor
		return globals()[name]
	raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
