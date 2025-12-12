"""
Generates structured mock capability results for demo runs.
"""
from __future__ import annotations

from typing import Any
from apps.tasks.models import Task
from apps.tasks.services.real_agent.models import CapabilityType, PlanTaskParameters
from apps.tasks.services.real_agent.payloads import build_result_payload


def build_mock_capability_result(task: Task) -> tuple[str, dict[str, Any]]:
	"""Return (summary, payload) pair for the task's capability."""
	capability = _resolve_capability(task.task_type)
	parameters = _extract_parameters(task.plan_context or {})

	if capability == CapabilityType.LIST_VMS:
		return _mock_vm_inventory(parameters)
	if capability == CapabilityType.LIST_PROJECTS:
		return _mock_projects(parameters)
	if capability == CapabilityType.LIST_SERVICE_ACCOUNTS:
		return _mock_service_accounts(parameters)
	if capability == CapabilityType.CHECK_BIGQUERY_API:
		return _mock_bigquery_status(parameters)
	return ('Mock execution completed', {})


def _resolve_capability(raw: str | None) -> CapabilityType:
	try:
		return CapabilityType(raw) if raw else CapabilityType.LIST_PROJECTS
	except ValueError:
		return CapabilityType.LIST_PROJECTS


def _extract_parameters(plan_context: dict[str, Any]) -> PlanTaskParameters:
	parameters = plan_context.get('parameters') if isinstance(plan_context, dict) else {}
	try:
		return PlanTaskParameters.model_validate(parameters or {})
	except Exception:
		return PlanTaskParameters()


def _mock_vm_inventory(parameters: PlanTaskParameters) -> tuple[str, dict[str, Any]]:
	project = parameters.project_id or 'demo-ops'
	resources = [
		{
			'name': 'edge-gateway',
			'status': 'RUNNING',
			'zone': parameters.zone or 'us-central1-a',
			'machineType': 'n2-standard-4',
			'internalIp': '10.80.0.5',
			'externalIp': '34.150.10.8',
		},
		{
			'name': 'analytics-worker-01',
			'status': 'RUNNING',
			'zone': parameters.zone or 'us-central1-b',
			'machineType': 'e2-standard-2',
			'internalIp': '10.80.0.12',
			'externalIp': None,
		},
		{
			'name': 'dr-secondary',
			'status': 'TERMINATED',
			'zone': parameters.zone or 'us-central1-c',
			'machineType': 'n1-standard-2',
			'internalIp': '10.80.0.21',
			'externalIp': None,
		},
	]
	running = sum(1 for row in resources if row['status'] == 'RUNNING')
	payload = build_result_payload(
		capability=CapabilityType.LIST_VMS,
		parameters=parameters,
		columns=[
			{'key': 'name', 'label': 'Instance'},
			{'key': 'status', 'label': 'Status'},
			{'key': 'zone', 'label': 'Zone'},
			{'key': 'machineType', 'label': 'Machine type'},
			{'key': 'internalIp', 'label': 'Internal IP'},
			{'key': 'externalIp', 'label': 'External IP'},
		],
		resources=resources,
		metrics={'total': len(resources), 'running': running},
		notes='mock_data',
	)
	summary = f'Mock: {running} of {len(resources)} VM instances running in project {project}'
	return summary, payload


def _mock_projects(parameters: PlanTaskParameters) -> tuple[str, dict[str, Any]]:
	resources = [
		{'projectId': 'alpha-observability', 'name': 'Alpha Observability', 'state': 'ACTIVE'},
		{'projectId': 'beta-data-platform', 'name': 'Beta Data Platform', 'state': 'ACTIVE'},
		{'projectId': 'sandbox-ml', 'name': 'Sandbox ML', 'state': 'ACTIVE'},
	]
	payload = build_result_payload(
		capability=CapabilityType.LIST_PROJECTS,
		parameters=parameters,
		columns=[
			{'key': 'projectId', 'label': 'Project ID'},
			{'key': 'name', 'label': 'Name'},
			{'key': 'state', 'label': 'State'},
		],
		resources=resources,
		metrics={'total': len(resources)},
		notes='mock_data',
	)
	return (f'Mock: {len(resources)} accessible projects', payload)


def _mock_service_accounts(parameters: PlanTaskParameters) -> tuple[str, dict[str, Any]]:
	project = parameters.project_id or 'demo-ops'
	resources = [
		{
			'displayName': 'CICD deployer',
			'email': f'cicd-deployer@{project}.iam.gserviceaccount.com',
			'disabled': False,
		},
		{
			'displayName': 'Analytics export',
			'email': f'analytics-export@{project}.iam.gserviceaccount.com',
			'disabled': False,
		},
		{
			'displayName': 'Legacy pipeline',
			'email': f'legacy-pipeline@{project}.iam.gserviceaccount.com',
			'disabled': True,
		},
	]
	payload = build_result_payload(
		capability=CapabilityType.LIST_SERVICE_ACCOUNTS,
		parameters=parameters,
		columns=[
			{'key': 'displayName', 'label': 'Service account'},
			{'key': 'email', 'label': 'Email'},
			{'key': 'disabled', 'label': 'Disabled'},
		],
		resources=resources,
		metrics={'total': len(resources), 'disabled': 1},
		notes='mock_data',
	)
	return (f'Mock: {len(resources)} service accounts found in {project}', payload)


def _mock_bigquery_status(parameters: PlanTaskParameters) -> tuple[str, dict[str, Any]]:
	project = parameters.project_id or 'demo-ops'
	resources = [
		{
			'api': 'bigquery.googleapis.com',
			'state': 'STATE_ENABLED',
			'updatedAt': parameters.additional_context or 'mock',
		}
	]
	payload = build_result_payload(
		capability=CapabilityType.CHECK_BIGQUERY_API,
		parameters=parameters,
		columns=[
			{'key': 'api', 'label': 'API'},
			{'key': 'state', 'label': 'State'},
			{'key': 'updatedAt', 'label': 'Checked at'},
		],
		resources=resources,
		metrics={'enabled': True},
		notes='mock_data',
	)
	return (f'Mock: BigQuery API is enabled for project {project}', payload)
