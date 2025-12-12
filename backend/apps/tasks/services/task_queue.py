"""
Task queue service for managing task execution order.
"""
import logging
from collections import deque
from typing import Optional
from apps.tasks.models import Task

logger = logging.getLogger(__name__)


class TaskQueue:
	"""
	Simple FIFO queue for task execution.
	Manages pending tasks and executes them sequentially.
	"""

	def __init__(self):
		self._queue: deque = deque()
		self._current_task: Optional[Task] = None

	def enqueue(self, task: Task) -> None:
		"""
		Add a task to the queue.

		Args:
			task: Task to enqueue
		"""
		if self.contains(task.id):
			logger.debug(f"Task {task.id} already queued; skipping enqueue")
			return
		self._queue.append(task)
		logger.info(f"Task {task.id} enqueued. Queue size: {len(self._queue)}")

	def dequeue(self) -> Optional[Task]:
		"""
		Get the next task from the queue.

		Returns:
			Next task, or None if queue is empty
		"""
		if self._queue:
			task = self._queue.popleft()
			self._current_task = task
			logger.info(f"Task {task.id} dequeued. Queue size: {len(self._queue)}")
			return task
		return None

	def get_current_task(self) -> Optional[Task]:
		"""
		Get the currently executing task.

		Returns:
			Current task, or None
		"""
		return self._current_task

	def clear_current_task(self) -> None:
		"""Clear the current task reference."""
		self._current_task = None

	def get_queue_size(self) -> int:
		"""
		Get the number of pending tasks.

		Returns:
			Queue size
		"""
		return len(self._queue)

	def clear(self) -> None:
		"""Clear all pending tasks."""
		self._queue.clear()
		logger.info("Task queue cleared")

	def contains(self, task_id: str) -> bool:
		"""
		Check if a task ID is already queued.

		Args:
			task_id: Task ID to check

		Returns:
			True if present in queue
		"""
		task_id_str = str(task_id)
		if self._current_task and str(self._current_task.id) == task_id_str:
			return True
		return any(str(task.id) == task_id_str for task in self._queue)

	def get_pending_tasks(self) -> list[Task]:
		"""
		Get list of pending tasks in queue.

		Returns:
			List of pending tasks
		"""
		return list(self._queue)


# Singleton instance
task_queue = TaskQueue()
