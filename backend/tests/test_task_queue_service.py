"""
Unit tests for the TaskQueue service.
"""
from types import SimpleNamespace

import pytest

from apps.tasks.services.task_queue import TaskQueue


def _make_task(task_id: str):
	return SimpleNamespace(id=task_id)


@pytest.mark.unit
def test_enqueue_and_dequeue_order_preserved():
	"""TaskQueue should behave as FIFO to keep automation predictable."""
	queue = TaskQueue()
	task_a = _make_task('task-a')
	task_b = _make_task('task-b')

	queue.enqueue(task_a)
	queue.enqueue(task_b)

	assert queue.get_queue_size() == 2
	assert queue.dequeue() == task_a
	assert queue.dequeue() == task_b
	assert queue.dequeue() is None


@pytest.mark.unit
def test_current_task_tracking_and_clear():
	"""get_current_task should reflect dequeued task until cleared."""
	queue = TaskQueue()
	queue.enqueue(_make_task('task-a'))
	queue.enqueue(_make_task('task-b'))

	queue.dequeue()
	assert queue.get_current_task().id == 'task-a'

	queue.clear_current_task()
	assert queue.get_current_task() is None


@pytest.mark.unit
def test_pending_tasks_returns_copy():
	"""get_pending_tasks should return a copy for safe iteration."""
	queue = TaskQueue()
	task_ids = ['one', 'two', 'three']
	for task_id in task_ids:
		queue.enqueue(_make_task(task_id))

	pending = queue.get_pending_tasks()
	assert [task.id for task in pending] == task_ids

	# Mutating returned list should not change queue contents
	pending.pop()
	assert queue.get_queue_size() == len(task_ids)
