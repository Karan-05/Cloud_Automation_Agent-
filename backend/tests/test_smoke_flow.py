"\"\"\"High-level smoke flow that mirrors the Submit → Review → Login → Run wizard.\"\"\""
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.sessions.models import BrowserSession
from apps.tasks.models import Task
from apps.screenshots.models import Screenshot


@pytest.fixture
def api_client():
	return APIClient()


@pytest.mark.django_db
def test_submit_execute_smoke_flow(api_client):
	"""Create a session, submit a task, execute it, and fetch screenshots."""
	session = BrowserSession.objects.create(
		is_active=True,
		gcp_logged_in=True,
		profile_path='/tmp/mock-profile',
	)

	queue_stub = Mock()
	queue_stub.contains.return_value = False
	queue_stub.enqueue = Mock()

	executor_stub = Mock()
	executor_stub.is_executing.return_value = False
	executor_stub.start_execution = Mock()

	with (
		patch('apps.tasks.views._get_task_queue', return_value=queue_stub),
		patch('apps.tasks.views._get_task_executor', return_value=executor_stub),
	):
		create_resp = api_client.post('/api/tasks/', {'command': 'List VM instances'}, format='json')
		assert create_resp.status_code == status.HTTP_201_CREATED
		task_id = create_resp.json()['task']['id']
		queue_stub.dequeue.side_effect = lambda: Task.objects.get(id=task_id)

		exec_resp = api_client.post(f'/api/tasks/{task_id}/execute/')
		assert exec_resp.status_code == status.HTTP_200_OK
		queue_stub.enqueue.assert_called_once()
		executor_stub.start_execution.assert_called_once()

	task = Task.objects.get(id=task_id)
	assert task.session_id == session.id
	task.status = 'completed'
	task.result_summary = 'Mock execution finished'
	task.save()

	# Seed one screenshot so the gallery endpoint returns evidence
	with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
		tmp_file.write(b'\x89PNG\r\n\x1a\n')
		tmp_file_path = Path(tmp_file.name)

	Screenshot.objects.create(
		task=task,
		step_number=1,
		file_path=str(tmp_file_path),
		action_description='Mock screenshot',
		url_at_capture='https://console.cloud.google.com/',
	)

	task_detail = api_client.get(f'/api/tasks/{task_id}/')
	assert task_detail.status_code == status.HTTP_200_OK
	assert task_detail.json()['status'] == 'completed'

	task_shots = api_client.get(f'/api/tasks/{task_id}/screenshots/')
	assert task_shots.status_code == status.HTTP_200_OK
	assert task_shots.json()['screenshots']

	global_shots = api_client.get(f'/api/screenshots/?task_id={task_id}')
	assert global_shots.status_code == status.HTTP_200_OK
