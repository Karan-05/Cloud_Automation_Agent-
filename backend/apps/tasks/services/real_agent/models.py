"""
Pydantic models describing planner/executor schemas for real agent mode.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


class CapabilityType(str, Enum):
	"""Limited set of safe, read-only console automations."""

	LIST_VMS = 'list_vms'
	LIST_PROJECTS = 'list_projects'
	LIST_SERVICE_ACCOUNTS = 'list_service_accounts'
	CHECK_BIGQUERY_API = 'check_bigquery_api'
	SHOW_IAM_POLICIES = 'show_iam_policies'


class PlanTaskParameters(BaseModel):
	"""Structured task parameters extracted from the natural-language request."""

	project_id: str | None = Field(default=None, description='GCP project identifier')
	zone: str | None = Field(default=None, description='GCP zone (e.g. us-central1-a)')
	region: str | None = Field(default=None, description='GCP region (e.g. us-central1)')
	api_service: str | None = Field(default=None, description='Fully qualified API service name')
	additional_context: str | None = None


class PlanStep(BaseModel):
	"""Single high-level automation step for the real agent."""

	step_id: str
	title: str
	description: str
	action: Literal['navigate', 'wait_table', 'extract_table', 'check_api', 'capture', 'gcp_api'] = 'navigate'
	url: str | None = None
	capture: bool = True
	metadata: dict[str, Any] = Field(default_factory=dict)


class TaskPlan(BaseModel):
	"""Planner output shared between backend and frontend."""

	supported: bool = True
	task_type: CapabilityType | None = None
	parameters: PlanTaskParameters = Field(default_factory=PlanTaskParameters)
	steps: list[PlanStep] = Field(default_factory=list)
	reason: str | None = None
	risk_level: Literal['low', 'medium', 'high'] = 'low'

	def short_steps(self) -> list[str]:
		return [step.description for step in self.steps]


class ActionResult(BaseModel):
	"""Result of executing a single console automation step."""

	step: int
	title: str
	status: Literal['pending', 'running', 'completed', 'failed']
	message: str | None = None
	metadata: dict[str, Any] = Field(default_factory=dict)
	screenshot_id: str | None = None


class ExecutionResult(BaseModel):
	"""Aggregate execution summary for a task."""

	success: bool
	summary: str
	error: str | None = None
	actions: list[ActionResult] = Field(default_factory=list)
