import { useState, useEffect } from 'react';
import { api } from '@/services/api';
import type { Task, Screenshot } from '@/types/task';

export function useHistory() {
	const [tasks, setTasks] = useState<Task[]>([]);
	const [selectedTask, setSelectedTask] = useState<Task | null>(null);
	const [screenshots, setScreenshots] = useState<Screenshot[]>([]);
	const [loading, setLoading] = useState(false);
	const [error, setError] = useState<string | null>(null);
	const [filters, setFilters] = useState<HistoryFilters>({});

	useEffect(() => {
		loadTasks();
	}, []);

	const loadTasks = async (overrideFilters?: HistoryFilters) => {
		setLoading(true);
		setError(null);
		const nextFilters = overrideFilters ?? filters;
		try {
			const taskList = await api.tasks.list({
				status: nextFilters.status,
				taskType: nextFilters.capability,
			});
			setTasks(taskList);
			if (overrideFilters) {
				setFilters(nextFilters);
			}
		} catch (err) {
			setError(err instanceof Error ? err.message : 'Failed to load tasks');
		} finally {
			setLoading(false);
		}
	};

	const loadTaskDetails = async (taskId: string) => {
		setLoading(true);
		setError(null);
		try {
			const task = await api.tasks.get(taskId);
			setSelectedTask(task);

			const taskScreenshots = await api.screenshots.getForTask(taskId);
			setScreenshots(taskScreenshots);
		} catch (err) {
			setError(err instanceof Error ? err.message : 'Failed to load task details');
		} finally {
			setLoading(false);
		}
	};

	const clearSelection = () => {
		setSelectedTask(null);
		setScreenshots([]);
	};

	const applyFilters = (next: HistoryFilters) => {
		loadTasks(next);
	};

	return {
		tasks,
		selectedTask,
		screenshots,
		loading,
		error,
		loadTasks,
		filters,
		applyFilters,
		loadTaskDetails,
		clearSelection,
	};
}

interface HistoryFilters {
	status?: string;
	capability?: string;
}
