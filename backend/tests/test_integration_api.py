"""
Basic integration tests that exercise key REST endpoints via Django's test client.
"""
import pytest
from django.test import Client
from apps.sessions.models import BrowserSession
from apps.tasks.models import Task


@pytest.mark.django_db
@pytest.mark.integration
def test_agent_status_endpoint():
	"""The agent status endpoint should always respond with the state payload."""
	client = Client()
	response = client.get('/api/agent/status/')

	assert response.status_code == 200
	data = response.json()
	for key in ['status', 'is_paused', 'is_running', 'current_task_id']:
		assert key in data


@pytest.mark.django_db
@pytest.mark.integration
def test_tasks_list_endpoint():
	"""Verify task listing returns serialized tasks for the active session."""
	client = Client()
	session = BrowserSession.objects.create()
	Task.objects.create(session=session, command='List buckets')

	response = client.get('/api/tasks/')

	assert response.status_code == 200
	data = response.json()
	assert 'results' in data
	assert data['results'][0]['command'] == 'List buckets'
