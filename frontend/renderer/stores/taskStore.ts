import { create } from 'zustand';
import type { Task, TaskState, TaskResult } from '@/types/task';
import { MAX_TASK_HISTORY } from '@/lib/constants';

interface TaskStore extends TaskState {
	submitTask: (command: string) => void;
	setCurrentTask: (task: Task | null) => void;
	completeTask: (result: TaskResult) => void;
	failTask: (error: string) => void;
	loadHistory: (history: Task[]) => void;
	addToHistory: (task: Task) => void;
}

export const useTaskStore = create<TaskStore>((set) => ({
	currentTask: null,
	history: [],

	submitTask: (command) =>
		set({
			currentTask: {
				id: `task-${Date.now()}`,
				command,
				status: 'pending',
				planSteps: [],
				isDryRun: false,
				requiresApproval: false,
				approved: false,
				createdAt: new Date().toISOString(),
				steps: 0,
				screenshots: [],
			},
		}),

	setCurrentTask: (currentTask) => set({ currentTask }),

	completeTask: (result) =>
		set((state) => {
			if (!state.currentTask) return state;

			const completedTask: Task = {
				...state.currentTask,
				status: 'completed',
				completedAt: new Date().toISOString(),
				result,
			};

			// Calculate duration if startedAt exists
			if (completedTask.startedAt) {
				const start = new Date(completedTask.startedAt).getTime();
				const end = new Date(completedTask.completedAt!).getTime();
				completedTask.duration = end - start;
			}

			const history = [completedTask, ...state.history];

			// Limit history
			if (history.length > MAX_TASK_HISTORY) {
				history.splice(MAX_TASK_HISTORY);
			}

			return {
				currentTask: null,
				history,
			};
		}),

	failTask: (error) =>
		set((state) => {
			if (!state.currentTask) return state;

			const failedTask: Task = {
				...state.currentTask,
				status: 'failed',
				completedAt: new Date().toISOString(),
				error,
			};

			// Calculate duration if startedAt exists
			if (failedTask.startedAt) {
				const start = new Date(failedTask.startedAt).getTime();
				const end = new Date(failedTask.completedAt!).getTime();
				failedTask.duration = end - start;
			}

			const history = [failedTask, ...state.history];

			// Limit history
			if (history.length > MAX_TASK_HISTORY) {
				history.splice(MAX_TASK_HISTORY);
			}

			return {
				currentTask: null,
				history,
			};
		}),

	loadHistory: (history) => set({ history }),

	addToHistory: (task) =>
		set((state) => {
			const history = [task, ...state.history];
			if (history.length > MAX_TASK_HISTORY) {
				history.splice(MAX_TASK_HISTORY);
			}
			return { history };
		}),
}));
