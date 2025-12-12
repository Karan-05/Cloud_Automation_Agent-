"""
Executes safe Google Cloud capabilities (list VMs, projects, etc.).
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any, Iterable

from django.utils import timezone
from google.api_core import exceptions as google_exceptions

try:
	from google.cloud import compute_v1, iam_admin_v1, resource_manager_v3, service_usage_v1
except ImportError as exc:  # pragma: no cover - import guard
	compute_v1 = None  # type: ignore[assignment]
	iam_admin_v1 = None  # type: ignore[assignment]
	resource_manager_v3 = None  # type: ignore[assignment]
	service_usage_v1 = None  # type: ignore[assignment]
	GOOGLE_IMPORT_ERROR = exc
else:  # pragma: no cover - exercised in integration
	GOOGLE_IMPORT_ERROR = None

from .models import CapabilityType, PlanTaskParameters
from .payloads import build_result_payload

logger = logging.getLogger(__name__)


class CapabilityExecutionError(RuntimeError):
	"""Raised when a capability cannot execute safely."""


class CapabilityResult:
	"""Structured result for capability execution."""

	def __init__(self, capability: CapabilityType, summary: str, payload: dict[str, Any]):
		self.capability = capability
		self.summary = summary
		self.payload = payload


class CapabilityService:
	"""Executes read-only Google Cloud API calls for supported capabilities."""

	def __init__(self):
		self._instances_client: compute_v1.InstancesClient | None = None
		self._projects_client: resource_manager_v3.ProjectsClient | None = None
		self._iam_client: iam_admin_v1.IAMClient | None = None
		self._service_usage_client: service_usage_v1.ServiceUsageClient | None = None

	async def execute(self, capability: CapabilityType, parameters: PlanTaskParameters) -> CapabilityResult:
		self._ensure_dependencies()
		if capability == CapabilityType.LIST_VMS:
			return await self._list_compute_instances(parameters)
		if capability == CapabilityType.LIST_PROJECTS:
			return await self._list_projects(parameters)
		if capability == CapabilityType.LIST_SERVICE_ACCOUNTS:
			return await self._list_service_accounts(parameters)
		if capability == CapabilityType.CHECK_BIGQUERY_API:
			return await self._check_bigquery_api(parameters)
		raise CapabilityExecutionError(f'Capability {capability} is not implemented.')

	def _ensure_dependencies(self) -> None:
		if GOOGLE_IMPORT_ERROR:
			raise CapabilityExecutionError(
				'Google Cloud libraries not installed. Install backend requirements via `uv pip install -r backend/requirements.txt`.'
			) from GOOGLE_IMPORT_ERROR

	def _instances_client_lazy(self) -> compute_v1.InstancesClient:
		if not self._instances_client:
			self._instances_client = compute_v1.InstancesClient()
		return self._instances_client

	def _projects_client_lazy(self) -> resource_manager_v3.ProjectsClient:
		if not self._projects_client:
			self._projects_client = resource_manager_v3.ProjectsClient()
		return self._projects_client

	def _iam_client_lazy(self) -> iam_admin_v1.IAMClient:
		if not self._iam_client:
			self._iam_client = iam_admin_v1.IAMClient()
		return self._iam_client

	def _service_usage_client_lazy(self) -> service_usage_v1.ServiceUsageClient:
		if not self._service_usage_client:
			self._service_usage_client = service_usage_v1.ServiceUsageClient()
		return self._service_usage_client

	async def _list_compute_instances(self, parameters: PlanTaskParameters) -> CapabilityResult:
		if not parameters.project_id:
			raise CapabilityExecutionError('Project id is required to list VM instances.')

		def _fetch() -> list[compute_v1.Instance]:
			client = self._instances_client_lazy()
			if parameters.zone:
				request = compute_v1.ListInstancesRequest(project=parameters.project_id, zone=parameters.zone)
				return list(client.list(request=request))
			request = compute_v1.AggregatedListInstancesRequest(project=parameters.project_id)
			instances: list[compute_v1.Instance] = []
			for zone_name, scoped_list in client.aggregated_list(request=request):
				if parameters.region and parameters.region not in zone_name:
					continue
				if not scoped_list.instances:
					continue
				for instance in scoped_list.instances:
					instances.append(instance)
					if len(instances) >= 50:
						return instances
			return instances

		try:
			instances = await asyncio.to_thread(_fetch)
		except google_exceptions.GoogleAPIError as exc:
			raise CapabilityExecutionError(f'Failed to list VM instances: {exc.message}') from exc

		resources = [self._serialize_instance(instance) for instance in instances]
		total = len(resources)
		running = sum(1 for item in resources if item.get('status') == 'RUNNING')
		summary = f'{running} of {total} VM instances running in project {parameters.project_id}'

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
			metrics={'total': total, 'running': running},
		)
		return CapabilityResult(CapabilityType.LIST_VMS, summary, payload)

	async def _list_projects(self, parameters: PlanTaskParameters) -> CapabilityResult:

		def _fetch() -> list[resource_manager_v3.Project]:
			client = self._projects_client_lazy()
			return list(client.list_projects(page_size=50))

		try:
			projects = await asyncio.to_thread(_fetch)
		except google_exceptions.GoogleAPIError as exc:
			raise CapabilityExecutionError(f'Failed to list projects: {exc.message}') from exc

		resources = [
			{
				'projectId': project.project_id,
				'name': project.display_name or project.project_id,
				'state': project.state.name if project.state else 'STATE_UNSPECIFIED',
			}
			for project in projects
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
		)
		summary = f'{len(resources)} accessible project(s) discovered'
		return CapabilityResult(CapabilityType.LIST_PROJECTS, summary, payload)

	async def _list_service_accounts(self, parameters: PlanTaskParameters) -> CapabilityResult:
		if not parameters.project_id:
			raise CapabilityExecutionError('Project id is required to list service accounts.')

		def _fetch() -> list[iam_admin_v1.types.ServiceAccount]:
			client = self._iam_client_lazy()
			name = f'projects/{parameters.project_id}'
			return list(client.list_service_accounts(request={'name': name, 'page_size': 50}))

		try:
			service_accounts = await asyncio.to_thread(_fetch)
		except google_exceptions.GoogleAPIError as exc:
			raise CapabilityExecutionError(f'Failed to list service accounts: {exc.message}') from exc

		resources = [
			{
				'email': account.email,
				'displayName': account.display_name or account.email,
				'disabled': account.disabled,
			}
			for account in service_accounts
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
			metrics={'total': len(resources)},
		)
		summary = f'{len(resources)} service account(s) found in project {parameters.project_id}'
		return CapabilityResult(CapabilityType.LIST_SERVICE_ACCOUNTS, summary, payload)

	async def _check_bigquery_api(self, parameters: PlanTaskParameters) -> CapabilityResult:
		if not parameters.project_id:
			raise CapabilityExecutionError('Project id is required to inspect API enablement.')

		service_name = parameters.api_service or 'bigquery.googleapis.com'

		def _fetch() -> service_usage_v1.types.Service:
			client = self._service_usage_client_lazy()
			name = f'projects/{parameters.project_id}/services/{service_name}'
			return client.get_service(name=name)

		try:
			service = await asyncio.to_thread(_fetch)
		except google_exceptions.NotFound as exc:
			raise CapabilityExecutionError(f'Service {service_name} not found for project {parameters.project_id}.') from exc
		except google_exceptions.GoogleAPIError as exc:
			raise CapabilityExecutionError(f'Failed to query API state: {exc.message}') from exc

		state = service.state.name if service.state else 'STATE_UNSPECIFIED'
		is_enabled = state == service_usage_v1.types.State.ENABLED.name

		payload = build_result_payload(
			capability=CapabilityType.CHECK_BIGQUERY_API,
			parameters=parameters,
			columns=[
				{'key': 'api', 'label': 'API'},
				{'key': 'state', 'label': 'State'},
				{'key': 'updatedAt', 'label': 'Checked at'},
			],
			resources=[
				{
					'api': service_name,
					'state': state,
					'updatedAt': timezone.now().isoformat(),
				}
			],
			metrics={'enabled': is_enabled},
		)
		summary = f'BigQuery API is {"enabled" if is_enabled else "disabled"} for project {parameters.project_id}'
		return CapabilityResult(CapabilityType.CHECK_BIGQUERY_API, summary, payload)

	def _serialize_instance(self, instance: compute_v1.Instance) -> dict[str, Any]:
		zone = instance.zone.split('/')[-1] if instance.zone else ''
		machine_type = instance.machine_type.split('/')[-1] if instance.machine_type else ''
		interface = instance.network_interfaces[0] if instance.network_interfaces else None
		internal_ip = getattr(interface, 'network_i_p', None) if interface else None
		external_ip = None
		if interface and interface.access_configs:
			external_ip = getattr(interface.access_configs[0], 'nat_i_p', None)

		return {
			'name': instance.name,
			'status': instance.status,
			'zone': zone,
			'machineType': machine_type,
			'internalIp': internal_ip,
			'externalIp': external_ip,
		}


capability_service = CapabilityService()
