"""
Helper utilities for generating mock action timelines.
"""
from __future__ import annotations

from typing import Any


def build_mock_actions(command: str, plan_steps: list[str] | None, role: str) -> list[dict[str, Any]]:
	"""
	Generate a small set of believable actions for mock executions.
	"""
	normalized_steps = [step.strip() for step in (plan_steps or []) if step and isinstance(step, str)]
	if not normalized_steps:
		normalized_steps = [command.strip()]

	role_label = role.capitalize() if role else 'Analyst'

	actions: list[dict[str, Any]] = [
		{
			'title': 'Confirm console access',
			'description': f'{role_label} verified login and project context.',
			'category': 'session',
			'delay_seconds': 0.5,
			'url': 'https://console.cloud.google.com/',
		},
	]

	for index, plan_step in enumerate(normalized_steps[:2], start=1):
		actions.append({
			'title': f'Execute plan step {index}',
			'description': plan_step,
			'category': 'action',
			'delay_seconds': 0.7,
			'url': 'https://console.cloud.google.com/',
		})

	actions.append({
		'title': 'Capture evidence & audit log',
		'description': 'Documented changes and synchronized audit events for review.',
		'category': 'evidence',
		'delay_seconds': 0.4,
		'url': 'https://console.cloud.google.com/',
	})

	return actions
