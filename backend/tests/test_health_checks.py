"""
Smoke and sanity tests for health check endpoints.
"""
import pytest
from django.test import Client


@pytest.fixture(scope='module')
def client():
	"""Reusable Django test client."""
	return Client()


@pytest.mark.django_db
@pytest.mark.smoke
def test_basic_health_endpoint(client):
	"""Basic /api/health/ should always respond with service metadata."""
	response = client.get('/api/health/')
	assert response.status_code == 200
	payload = response.json()
	assert payload['status'] == 'healthy'
	assert payload['service'] == 'cloud-console-manager-backend'
	assert 'version' in payload


@pytest.mark.django_db
@pytest.mark.sanity
def test_browser_health_endpoint_reports_status(client):
	"""Browser health endpoint should return deterministic keys."""
	response = client.get('/api/health/browser/')
	assert response.status_code == 200
	payload = response.json()
	assert set(payload.keys()) == {'status', 'browser'}
	assert 'is_running' in payload['browser']
	assert 'ws_endpoint' in payload['browser']


@pytest.mark.django_db
@pytest.mark.sanity
def test_agent_health_endpoint_reports_state(client):
	"""Agent health endpoint should always return agent state payload."""
	response = client.get('/api/health/agent/')
	assert response.status_code == 200
	payload = response.json()
	assert payload['status'] == 'healthy'
	assert set(payload['agent'].keys()) == {
		'status',
		'is_running',
		'is_paused',
		'current_task_id',
	}
