"""
Unit tests for the natural-language planner.
"""
from apps.tasks.services.real_agent.planner import plan_task
from apps.tasks.services.real_agent.models import CapabilityType


def test_planner_detects_vm_inventory():
	command = 'Tell me how many VM instances are running in project demo-core in us-central1-a.'
	plan = plan_task(command, role='analyst')

	assert plan.supported is True
	assert plan.task_type == CapabilityType.LIST_VMS
	assert plan.parameters.project_id == 'demo-core'
	assert plan.parameters.zone == 'us-central1-a'
	assert len(plan.steps) == 3


def test_planner_detects_bigquery_api():
	command = 'Check if the BigQuery API is enabled for project finance-data.'
	plan = plan_task(command)

	assert plan.supported is True
	assert plan.task_type == CapabilityType.CHECK_BIGQUERY_API
	assert plan.parameters.project_id == 'finance-data'
	assert plan.parameters.api_service == 'bigquery.googleapis.com'


def test_planner_handles_unsupported_command():
	command = 'Scale the GKE cluster and enable autoscaling.'
	plan = plan_task(command)

	assert plan.supported is False
	assert 'Supported capabilities' in (plan.reason or '')
