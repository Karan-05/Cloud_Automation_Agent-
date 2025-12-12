"""
Planner that classifies natural-language tasks into supported console automations.
"""
from __future__ import annotations

import logging
import re

from .models import CapabilityType, PlanStep, PlanTaskParameters, TaskPlan

logger = logging.getLogger(__name__)

PROJECT_PATTERN = re.compile(r'(?:project|proj(?:ect)?)\s*[:=]?\s*([a-z0-9\-]+)', re.IGNORECASE)
ZONE_PATTERN = re.compile(r'(?:zone|zones?)\s*[:=]?\s*([a-z0-9\-]+)', re.IGNORECASE)
REGION_PATTERN = re.compile(r'(?:region|location)\s*[:=]?\s*([a-z0-9\-]+)', re.IGNORECASE)
LOCATION_HINT_PATTERN = re.compile(r'(?:in|within)\s+([a-z]+-[a-z0-9]+[0-9](?:-[a-z])?)', re.IGNORECASE)

SUPPORTED_CAPABILITIES = {
	CapabilityType.LIST_VMS: 'List Compute Engine VM instances',
	CapabilityType.LIST_PROJECTS: 'List accessible GCP projects',
	CapabilityType.LIST_SERVICE_ACCOUNTS: 'List service accounts in a project',
	CapabilityType.CHECK_BIGQUERY_API: 'Check if the BigQuery API is enabled',
}


class TaskPlanner:
	"""Planner entrypoint used by task creation and run review."""

	def plan(self, command: str, role: str | None = None) -> TaskPlan:
		normalized = (command or '').lower()
		parameters = self._extract_parameters(command or '')

		if self._matches_vm_inventory(normalized):
			return self._build_list_vms_plan(parameters)

		if self._matches_project_list(normalized):
			return self._build_list_projects_plan(parameters)

		if self._matches_service_accounts(normalized):
			return self._build_service_accounts_plan(parameters)

		if self._matches_bigquery_api(normalized):
			return self._build_bigquery_api_plan(parameters)

		reason = (
			"This command is not supported yet. Supported capabilities: "
			+ ', '.join(description for description in SUPPORTED_CAPABILITIES.values())
		)
		logger.info("Planner rejected command: %s", reason)
		return TaskPlan(
			supported=False,
			reason=reason,
			steps=[],
			parameters=parameters,
		)

	def _matches_vm_inventory(self, normalized: str) -> bool:
		keywords = [' vm', 'vms', 'compute engine', 'gce', 'instance']
		return any(keyword in normalized for keyword in keywords)

	def _matches_project_list(self, normalized: str) -> bool:
		return 'project' in normalized and 'list' in normalized

	def _matches_service_accounts(self, normalized: str) -> bool:
		return 'service account' in normalized or ('iam' in normalized and 'account' in normalized)

	def _matches_bigquery_api(self, normalized: str) -> bool:
		return 'bigquery' in normalized and ('api' in normalized or 'data' in normalized)

	def _extract_parameters(self, command: str) -> PlanTaskParameters:
		project_id = self._match_pattern(PROJECT_PATTERN, command)
		zone = self._match_pattern(ZONE_PATTERN, command)
		region = self._match_pattern(REGION_PATTERN, command)

		location_hint = self._match_pattern(LOCATION_HINT_PATTERN, command)
		if location_hint:
			if location_hint.count('-') >= 2 and not zone:
				zone = location_hint
			elif location_hint.count('-') >= 1 and not region:
				region = location_hint

		if not region and zone and zone.count('-') >= 2:
			region = '-'.join(zone.split('-')[:2])

		api_service = 'bigquery.googleapis.com' if 'bigquery' in command.lower() else None

		return PlanTaskParameters(
			project_id=project_id,
			zone=zone,
			region=region,
			api_service=api_service,
			additional_context=command.strip(),
		)

	def _build_list_vms_plan(self, params: PlanTaskParameters) -> TaskPlan:
		query_params = []
		if params.project_id:
			query_params.append(f'project={params.project_id}')
		if params.zone:
			query_params.append(f'zone={params.zone}')
		url_suffix = '&'.join(query_params)
		target_url = 'https://console.cloud.google.com/compute/instances'
		if url_suffix:
			target_url = f'{target_url}?{url_suffix}'

		steps = [
			PlanStep(
				step_id='open_compute',
				title='Open Compute Engine',
				description='Navigate to the Compute Engine instances list for the selected project.',
				action='navigate',
				url=target_url,
			),
			PlanStep(
				step_id='api_instances',
				title='Fetch VM inventory',
				description='Use the Compute API to list VM instances with status and machine type.',
				action='gcp_api',
				capture=False,
				metadata={'capability': CapabilityType.LIST_VMS.value},
			),
			PlanStep(
				step_id='capture_compute',
				title='Capture compute evidence',
				description='Capture a screenshot of the Compute Engine inventory for audit.',
				action='capture',
			),
		]

		return TaskPlan(
			supported=True,
			task_type=CapabilityType.LIST_VMS,
			parameters=params,
			steps=steps,
			risk_level='low',
		)

	def _build_list_projects_plan(self, params: PlanTaskParameters) -> TaskPlan:
		steps = [
			PlanStep(
				step_id='open_resource_manager',
				title='Open Resource Manager',
				description='Navigate to the Cloud Resource Manager project list.',
				action='navigate',
				url='https://console.cloud.google.com/cloud-resource-manager',
			),
			PlanStep(
				step_id='api_projects',
				title='Fetch accessible projects',
				description='Use the Resource Manager API to enumerate accessible projects.',
				action='gcp_api',
				capture=False,
				metadata={'capability': CapabilityType.LIST_PROJECTS.value},
			),
			PlanStep(
				step_id='capture_projects',
				title='Capture project roster',
				description='Capture screenshot evidence of the project list.',
				action='capture',
			),
		]
		return TaskPlan(
			supported=True,
			task_type=CapabilityType.LIST_PROJECTS,
			parameters=params,
			steps=steps,
			risk_level='low',
		)

	def _build_service_accounts_plan(self, params: PlanTaskParameters) -> TaskPlan:
		if not params.project_id:
			return TaskPlan(
				supported=False,
				reason='Service account inventory requires a project id (e.g. "project prod-analytics").',
				parameters=params,
			)

		target_url = f'https://console.cloud.google.com/iam-admin/serviceaccounts?project={params.project_id}'
		steps = [
			PlanStep(
				step_id='open_service_accounts',
				title='Open service accounts console',
				description=f'Load service accounts for project {params.project_id}.',
				action='navigate',
				url=target_url,
			),
			PlanStep(
				step_id='api_service_accounts',
				title='Fetch service accounts',
				description='Use the IAM Admin API to list service accounts, owners, and status.',
				action='gcp_api',
				capture=False,
				metadata={'capability': CapabilityType.LIST_SERVICE_ACCOUNTS.value},
			),
			PlanStep(
				step_id='capture_service_accounts',
				title='Capture IAM evidence',
				description='Capture screenshot of the IAM service accounts table.',
				action='capture',
			),
		]
		return TaskPlan(
			supported=True,
			task_type=CapabilityType.LIST_SERVICE_ACCOUNTS,
			parameters=params,
			steps=steps,
			risk_level='medium',
		)

	def _build_bigquery_api_plan(self, params: PlanTaskParameters) -> TaskPlan:
		if not params.project_id:
			return TaskPlan(
				supported=False,
				reason='BigQuery API verification requires a project id.',
				parameters=params,
			)

		url = f'https://console.cloud.google.com/apis/library/bigquery.googleapis.com?project={params.project_id}'
		steps = [
			PlanStep(
				step_id='open_bigquery_api',
				title='Open BigQuery API page',
				description='Navigate to the BigQuery API page in Cloud Console.',
				action='navigate',
				url=url,
			),
			PlanStep(
				step_id='api_bigquery_status',
				title='Check API status',
				description='Use the Service Usage API to verify if BigQuery API is enabled.',
				action='gcp_api',
				capture=False,
				metadata={
					'capability': CapabilityType.CHECK_BIGQUERY_API.value,
					'api_service': params.api_service or 'bigquery.googleapis.com',
				},
			),
			PlanStep(
				step_id='capture_bigquery_api',
				title='Capture API evidence',
				description='Capture screenshot of the BigQuery API enablement page.',
				action='capture',
			),
		]
		return TaskPlan(
			supported=True,
			task_type=CapabilityType.CHECK_BIGQUERY_API,
			parameters=params,
			steps=steps,
			risk_level='low',
		)

	@staticmethod
	def _match_pattern(pattern: re.Pattern, value: str) -> str | None:
		match = pattern.search(value)
		return match.group(1) if match else None


def plan_task(command: str, role: str | None = None) -> TaskPlan:
	"""Convenience wrapper used by Django views."""
	planner = TaskPlanner()
	return planner.plan(command, role)
