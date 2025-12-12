export type TaskStatus =
	| 'pending'
	| 'approval_required'
	| 'approved'
	| 'running'
	| 'completed'
	| 'failed'
	| 'paused'
	| 'cancelled';

export type TaskActionStatus = 'pending' | 'in_progress' | 'completed' | 'failed';

export interface TaskAction {
	step: number;
	title?: string;
	description?: string;
	category?: string;
	status: TaskActionStatus;
	startedAt?: string;
	completedAt?: string;
	metadata?: Record<string, string>;
	evidence?: {
		screenshotId?: string;
		url?: string;
	};
	updatedAt?: string;
}

export interface TaskMetrics {
	mode?: 'mock' | 'live' | 'dry_run';
	stepsPlanned?: number;
	actionsTotal?: number;
	actionsCompleted?: number;
	screenshotsCaptured?: number;
	resourcesDiscovered?: number;
	startedAt?: string;
	completedAt?: string;
	status?: string;
	durationSeconds?: number;
	error?: string;
}

export interface Task {
	id: string;
	command: string;
	planSteps: string[];
	taskType?: string | null;
	planContext?: Record<string, unknown> | null;
	isSupported?: boolean;
	unsupportedReason?: string | null;
	status: TaskStatus;
	isDryRun: boolean;
	requiresApproval: boolean;
	approved: boolean;
	createdByRole?: string;
	businessSummary?: string;
	createdAt: string;
	startedAt?: string;
	completedAt?: string;
	duration?: number;
	steps: number;
	screenshots: Screenshot[];
	result?: TaskResult;
	error?: string;
	actionLog?: TaskAction[];
	metrics?: TaskMetrics;
}

export interface TaskComment {
	id: string;
	task: string;
	authorRole: string;
	message: string;
	createdAt: string;
}

export interface TaskResult {
	success: boolean;
	message: string;
	payload?: CapabilityResultPayload;
}

export interface Screenshot {
	id: string;
	taskId: string;
	url: string;
	caption: string;
	timestamp: string;
}

export interface TaskState {
	currentTask: Task | null;
	history: Task[];
}

export interface ResultColumn {
	key: string;
	label: string;
	align?: 'left' | 'center' | 'right';
}

export interface CapabilityResultPayload {
	capability: string;
	columns?: ResultColumn[];
	resources?: Record<string, unknown>[];
	metrics?: Record<string, number | string | boolean>;
	parameters?: Record<string, unknown>;
	generatedAt?: string;
	notes?: string;
}
