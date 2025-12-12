import { useEffect } from 'react';
import { useTaskStore } from '@/stores/taskStore';
import { useWebSocket } from './useWebSocket';
import { api } from '@/services/api';
import type { TaskResult } from '@/types/task';

export function useTasks() {
	const { currentTask, history } = useTaskStore();
	const { subscribe } = useWebSocket();

	useEffect(() => {
		// Load initial task history
		loadHistory();

		// Subscribe to task completion events
		const unsubCompleted = subscribe('task.completed', (data: unknown) => {
			if (typeof data === 'object' && data !== null) {
				const result = data as TaskResult;
				useTaskStore.getState().completeTask(result);
			}
		});

		// Subscribe to task failure events
		const unsubFailed = subscribe('task.failed', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'error' in data) {
				useTaskStore.getState().failTask((data as { error: string }).error);
			}
		});

		return () => {
			unsubCompleted();
			unsubFailed();
		};
	}, [subscribe]);

	const loadHistory = async () => {
		try {
			const tasks = await api.tasks.list();
			useTaskStore.getState().loadHistory(tasks);
		} catch (error) {
			console.error('Failed to load task history:', error);
		}
	};

	const pauseTask = async (taskId: string) => {
		try {
			await api.tasks.pause(taskId);
		} catch (error) {
			console.error('Failed to pause task:', error);
			throw error;
		}
	};

	const resumeTask = async (taskId: string) => {
		try {
			await api.tasks.resume(taskId);
		} catch (error) {
			console.error('Failed to resume task:', error);
			throw error;
		}
	};

	return {
		currentTask,
		history,
		loadHistory,
		pauseTask,
		resumeTask,
	};
}
