import { API_BASE_URL } from '@/lib/constants';
import type {
	Task,
	TaskResult,
	Screenshot,
	TaskStatus,
	TaskComment,
	TaskAction,
	TaskMetrics,
	TaskActionStatus,
	CapabilityResultPayload,
} from '@/types/task';
import type { ChatMessage, MessageType } from '@/types/chat';
import type { Session } from '@/types/session';

// API Response types (snake_case from backend)
interface APISession {
	id: string;
	is_active: boolean;
	gcp_logged_in: boolean;
	created_at: string;
	updated_at: string;
	user_name: string;
	user_role: string;
	permission_grants?: Record<string, boolean>;
	profile_path?: string;
	cookies_path?: string;
}

interface APISessionStatusResponse {
	has_active_session: boolean;
	session: APISession | null;
}

interface APILoginStatusResponse {
	is_logged_in: boolean;
	session_id: string | null;
	session?: APISession | null;
}

interface APITask {
	id: string;
	session?: string;
	command: string;
	status: TaskStatus;
	task_type?: string;
	plan_context?: Record<string, unknown>;
	is_supported?: boolean;
	unsupported_reason?: string | null;
	is_dry_run: boolean;
	requires_approval: boolean;
	approved: boolean;
	created_by_role?: string;
	business_summary?: string;
	plan_steps?: string[];
	created_at: string;
	started_at: string | null;
	completed_at: string | null;
	error_message: string | null;
	result_summary: string | null;
	result_payload?: Record<string, unknown> | null;
	action_log?: APIActionLogEntry[];
	metrics?: APITaskMetrics;
}

interface APIActionEvidence {
	screenshot_id?: string;
	url?: string;
}

interface APIActionLogEntry {
	step?: number;
	title?: string;
	description?: string;
	category?: string;
	status?: string;
	started_at?: string;
	completed_at?: string;
	updated_at?: string;
	evidence?: APIActionEvidence;
	metadata?: Record<string, unknown>;
}

interface APITaskMetrics {
	mode?: 'mock' | 'live' | 'dry_run';
	steps_planned?: number;
	actions_total?: number;
	actions_completed?: number;
	screenshots_captured?: number;
	resources_discovered?: number;
	started_at?: string;
	completed_at?: string;
	status?: string;
	duration_seconds?: number;
	error?: string;
}

interface APIScreenshot {
	id: string;
	task: string;
	file_path?: string;
	image_url?: string;
	created_at: string;
	action_description?: string;
	url_at_capture?: string;
	metadata?: {
		width?: number;
		height?: number;
		action?: string;
		url?: string;
	};
}

interface APIChatMessage {
	id: string;
	task?: string;
	message_type: string;
	content: string;
	metadata?: Record<string, unknown>;
	created_at: string;
}

interface APIComment {
	id: string;
	task: string;
	author_role: string;
	message: string;
	created_at: string;
}

interface APIAuditLog {
	id: string;
	event_type: string;
	actor_role: string;
	message: string;
	metadata: Record<string, unknown>;
	created_at: string;
	task?: string;
	session?: string;
}

interface APIMetrics {
	total_tasks: number;
	pending_tasks: number;
	running_tasks: number;
	completed_tasks: number;
	failed_tasks: number;
	roles: Record<string, number>;
}

// Response wrappers
interface APISessionResponse {
	message: string;
	session: APISession;
}

interface APITaskResponse {
	message: string;
	task: APITask;
}

const unwrapList = <T>(payload: unknown, fallbackKeys: string[] = []): T[] => {
	if (Array.isArray(payload)) {
		return payload as T[];
	}

	if (payload && typeof payload === 'object') {
		const container = payload as Record<string, unknown>;
		const keys = ['results', ...fallbackKeys];
		for (const key of keys) {
			const maybe = container[key];
			if (Array.isArray(maybe)) {
				return maybe as T[];
			}
		}
	}

	return [];
};

const extractTaskPayload = (payload: APITask | APITaskResponse): APITask => {
	if ((payload as APITaskResponse).task) {
		return (payload as APITaskResponse).task;
	}
	return payload as APITask;
};

const transformActionLog = (entries?: APIActionLogEntry[]): TaskAction[] => {
	if (!entries || entries.length === 0) {
		return [];
	}

	return entries
		.map((entry) => {
			const evidence = entry.evidence
				? {
						screenshotId: entry.evidence.screenshot_id,
						url: entry.evidence.url,
				  }
				: undefined;
			return {
				step: entry.step ?? 0,
				title: entry.title,
				description: entry.description,
				category: entry.category,
				status: (entry.status as TaskActionStatus) || 'in_progress',
				startedAt: entry.started_at,
				completedAt: entry.completed_at,
				updatedAt: entry.updated_at,
				evidence,
				metadata: entry.metadata as Record<string, string> | undefined,
			} satisfies TaskAction;
		})
		.sort((a, b) => a.step - b.step);
};

const transformMetrics = (metrics?: APITaskMetrics): TaskMetrics | undefined => {
	if (!metrics) {
		return undefined;
	}

	return {
		mode: metrics.mode,
		stepsPlanned: metrics.steps_planned,
		actionsTotal: metrics.actions_total,
		actionsCompleted: metrics.actions_completed,
		screenshotsCaptured: metrics.screenshots_captured,
		resourcesDiscovered: metrics.resources_discovered,
		startedAt: metrics.started_at,
		completedAt: metrics.completed_at,
		status: metrics.status,
		durationSeconds: metrics.duration_seconds,
		error: metrics.error,
	};
};

const buildTaskResult = (apiTask: APITask): TaskResult | undefined => {
	const payload = (apiTask.result_payload as CapabilityResultPayload) || undefined;
	if (!apiTask.result_summary && !payload) {
		return undefined;
	}
	return {
		success: apiTask.status === 'completed',
		message: apiTask.result_summary || (payload ? 'Result ready' : ''),
		payload,
	};
};

// Transformation functions
const transformers = {
	session: (apiSession: APISession): Session => ({
		id: apiSession.id,
		isConnected: apiSession.is_active,
		isLoggedIn: apiSession.gcp_logged_in,
		startedAt: apiSession.created_at,
		lastActivityAt: apiSession.updated_at,
		role: apiSession.user_role,
		userName: apiSession.user_name,
		permissions: apiSession.permission_grants,
	}),

	task: (apiTask: APITask): Task => {
		const calculateDuration = (started: string | null, completed: string | null): number | undefined => {
			if (!started || !completed) return undefined;
			return new Date(completed).getTime() - new Date(started).getTime();
		};
		const taskResult = buildTaskResult(apiTask);

		return {
			id: apiTask.id,
			command: apiTask.command,
			planSteps: apiTask.plan_steps || [],
			taskType: apiTask.task_type,
			planContext: apiTask.plan_context,
			isSupported: apiTask.is_supported ?? true,
			unsupportedReason: apiTask.unsupported_reason || undefined,
			status: apiTask.status,
			isDryRun: apiTask.is_dry_run ?? false,
			requiresApproval: apiTask.requires_approval ?? false,
			approved: apiTask.approved ?? false,
			createdByRole: apiTask.created_by_role,
			businessSummary: apiTask.business_summary || undefined,
			createdAt: apiTask.created_at,
			startedAt: apiTask.started_at || undefined,
			completedAt: apiTask.completed_at || undefined,
			duration: calculateDuration(apiTask.started_at, apiTask.completed_at),
			steps: (apiTask.plan_steps || []).length,
			screenshots: [],
			result: taskResult,
			error: apiTask.error_message || undefined,
			actionLog: transformActionLog(apiTask.action_log),
			metrics: transformMetrics(apiTask.metrics),
		};
	},

	screenshot: (apiScreenshot: APIScreenshot): Screenshot => ({
		id: apiScreenshot.id,
		taskId: apiScreenshot.task,
		url: apiScreenshot.image_url || apiScreenshot.file_path || '',
		caption: apiScreenshot.metadata?.action || apiScreenshot.action_description || '',
		timestamp: apiScreenshot.created_at,
	}),

	chatMessage: (apiMessage: APIChatMessage): ChatMessage => ({
		id: apiMessage.id,
		type: apiMessage.message_type as MessageType,
		content: apiMessage.content,
		timestamp: apiMessage.created_at,
		metadata: apiMessage.metadata,
	}),

	comment: (apiComment: APIComment): TaskComment => ({
		id: apiComment.id,
		task: apiComment.task,
		authorRole: apiComment.author_role,
		message: apiComment.message,
		createdAt: apiComment.created_at,
	}),
};

class APIClient {
	private baseURL: string;

	constructor(baseURL: string) {
		this.baseURL = baseURL;
	}

	private async request<T>(
		endpoint: string,
		options: RequestInit = {}
	): Promise<T> {
		const url = `${this.baseURL}${endpoint}`;
		const response = await fetch(url, {
			...options,
			headers: {
				'Content-Type': 'application/json',
				...options.headers,
			},
		});

		if (!response.ok) {
			const error = await response.text();
			throw new Error(`API Error: ${response.status} - ${error}`);
		}

		return response.json();
	}

	// Session endpoints
	sessions = {
		start: async (payload: { userName: string; userRole: string }) => {
			const response = await this.request<APISessionResponse>('/api/sessions/start/', {
				method: 'POST',
				body: JSON.stringify({
					user_name: payload.userName,
					user_role: payload.userRole,
				}),
			});
			return transformers.session(response.session);
		},

		current: async () => {
			const response = await this.request<APISessionStatusResponse>('/api/sessions/current/');
			if (!response.has_active_session || !response.session) {
				return null;
			}
			return transformers.session(response.session);
		},

		stop: async () => {
			await this.request<{ message: string }>('/api/sessions/stop/', { method: 'POST' });
		},

		confirmLogin: async () => {
			await this.request<void>('/api/sessions/confirm-login/', { method: 'POST' });
		},

		loginStatus: async () => {
			return this.request<APILoginStatusResponse>('/api/sessions/login-status/');
		},
	};

	// Task endpoints
	tasks = {
		submit: async (command: string, options?: { dryRun?: boolean; businessSummary?: string }) => {
			const response = await this.request<APITaskResponse | APITask>('/api/tasks/', {
				method: 'POST',
				body: JSON.stringify({
					command,
					is_dry_run: options?.dryRun ?? false,
					business_summary: options?.businessSummary || '',
				}),
			});
			return transformers.task(extractTaskPayload(response));
		},

		list: async (filters?: { status?: string; taskType?: string }) => {
			const query = new URLSearchParams();
			if (filters?.status) {
				query.set('status', filters.status);
			}
			if (filters?.taskType) {
				query.set('task_type', filters.taskType);
			}
			const qs = query.toString();
			const payload = await this.request<unknown>(`/api/tasks/${qs ? `?${qs}` : ''}`);
			const tasks = unwrapList<APITask>(payload);
			return tasks.map(transformers.task);
		},

		get: async (id: string) => {
			const apiTask = await this.request<APITask>(`/api/tasks/${id}/`);
			return transformers.task(apiTask);
		},

		current: async () => {
			const apiTask = await this.request<{ has_current_task: boolean; task: APITask | null }>('/api/tasks/current/');
			if (!apiTask.has_current_task || !apiTask.task) {
				return null;
			}
			return transformers.task(apiTask.task);
		},

		pause: async (id: string) => {
			await this.request<{ message: string }>(`/api/tasks/${id}/pause/`, { method: 'POST' });
		},

		resume: async (id: string) => {
			await this.request<{ message: string }>(`/api/tasks/${id}/resume/`, { method: 'POST' });
		},

		cancel: async (id: string) => {
			await this.request<{ message: string }>(`/api/tasks/${id}/cancel/`, { method: 'POST' });
		},

		execute: async (id: string) => {
			const response = await this.request<{ message: string; task: APITask }>(`/api/tasks/${id}/execute/`, { method: 'POST' });
			return {
				message: response.message,
				task: transformers.task(response.task),
			};
		},

		approve: async (id: string) => {
			await this.request<{ message: string }>(`/api/tasks/${id}/approve/`, { method: 'POST' });
		},

		getEvidence: async (id: string) => {
			const response = await this.request<{
				task: APITask;
				screenshots: APIScreenshot[];
				comments: APIComment[];
			}>(`/api/tasks/${id}/evidence/`);
			return {
				task: transformers.task(response.task),
				screenshots: response.screenshots.map(transformers.screenshot),
				comments: response.comments.map(transformers.comment),
			};
		},

		getComments: async (id: string) => {
			const response = await this.request<APIComment[]>(`/api/tasks/${id}/comments/`);
			return response.map(transformers.comment);
		},

		addComment: async (id: string, message: string) => {
			await this.request<{ message: string }>(`/api/tasks/${id}/comments/`, {
				method: 'POST',
				body: JSON.stringify({ message }),
			});
		},
	};

	// Chat endpoints
	chat = {
		getMessages: async () => {
			const messages = await this.request<APIChatMessage[]>('/api/chat/messages/');
			return messages.map(transformers.chatMessage);
		},
	};

	// Screenshot endpoints
	screenshots = {
		getForTask: async (taskId: string) => {
			const payload = await this.request<{ screenshots?: APIScreenshot[] } | APIScreenshot[]>(`/api/tasks/${taskId}/screenshots/`);
			const screenshots = unwrapList<APIScreenshot>(payload, ['screenshots']);
			return screenshots.map(transformers.screenshot);
		},
	};

	// Agent endpoints
	agent = {
		getStatus: async () => {
			return this.request<{
				status: string;
				is_paused: boolean;
				current_task: string | null;
				browser_connected: boolean;
			}>('/api/agent/status/');
		},

		pause: async () => {
			await this.request<{ message: string }>('/api/agent/pause/', { method: 'POST' });
		},

		resume: async () => {
			await this.request<{ message: string }>('/api/agent/resume/', { method: 'POST' });
		},

		getBrowserInfo: async () => {
			return this.request<{
				cdp_url: string;
				debug_port: number;
				ready: boolean;
			}>('/api/agent/browser-info/');
		},
	};

	audit = {
		getLogs: async () => {
			const logs = await this.request<APIAuditLog[]>('/api/audit/logs/');
			return logs;
		},
		getMetrics: async () => {
			return this.request<APIMetrics>('/api/audit/metrics/');
		},
	};

	health = {
		check: async () => {
			return this.request<{ status: string }>('/health');
		},
	};
}

export const api = new APIClient(API_BASE_URL);

export const __testables = {
	transformers,
};
