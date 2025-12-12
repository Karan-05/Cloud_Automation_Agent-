"""
Utilities to convert natural-language commands into lightweight plans.
"""
from __future__ import annotations

from apps.tasks.services.real_agent import plan_task


def build_plan_steps(command: str) -> list[str]:
	"""
	Legacy helper that now proxies to the structured planner.
	"""
	return plan_task(command, role=None).short_steps()
