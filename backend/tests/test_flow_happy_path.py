"""
End-to-end happy path that exercises the mock agent flow.
"""
from __future__ import annotations

import asyncio
import time
from unittest.mock import patch

import pytest
from rest_framework import status
from rest_framework.test import APIClient


class _InlineQueue:
	def __init__(self):
		self._items: list = []

	def enqueue(self, task):
		self._items.append(task)

	def dequeue(self):
		return self._items.pop(0) if self._items else None

	def contains(self, task_id):
		return any(str(item.id) == str(task_id) for item in self._items)


class _InlineExecutor:
	def __init__(self):
		from apps.tasks.services.task_executor import TaskExecutor
		self._executor = TaskExecutor()

	def is_executing(self):
		return False

	def start_execution(self, task):
		asyncio.run(self._executor.execute(task))


@pytest.mark.django_db
def test_mock_agent_generates_actions_and_evidence(settings):
	settings.AGENT_USE_MOCK = True
	client = APIClient()

	session_resp = client.post('/api/sessions/start/', {'user_role': 'analyst', 'user_name': 'Smoke QA'}, format='json')
	assert session_resp.status_code == status.HTTP_201_CREATED

	task_resp = client.post('/api/tasks/', {'command': 'List active service accounts in project demo-sample and export as CSV'}, format='json')
	assert task_resp.status_code == status.HTTP_201_CREATED
	task_id = task_resp.json()['task']['id']

	queue = _InlineQueue()
	executor = _InlineExecutor()

	with (
		patch('apps.tasks.views._get_task_queue', return_value=queue),
		patch('apps.tasks.views._get_task_executor', return_value=executor),
	):
		run_resp = client.post(f'/api/tasks/{task_id}/execute/')
		assert run_resp.status_code == status.HTTP_200_OK

	task_data = {}
	for _ in range(15):
		task_detail = client.get(f'/api/tasks/{task_id}/')
		assert task_detail.status_code == status.HTTP_200_OK
		task_data = task_detail.json()
		if task_data['status'] == 'completed':
			break
		time.sleep(0.2)
	else:
		pytest.fail('Task did not complete in mock mode')

	assert task_data['result_summary']
	assert task_data['result_payload']
	assert task_data['action_log']
	assert task_data['metrics']['actions_completed'] == len(task_data['action_log'])

	screenshot_resp = client.get(f'/api/tasks/{task_id}/screenshots/')
	assert screenshot_resp.status_code == status.HTTP_200_OK
	assert screenshot_resp.json()['screenshots']
