import { type AgentStatus } from '@/types/agent';
import { type TaskStatus } from '@/types/task';
import { type MessageType } from '@/types/chat';
import { AGENT_STATUS_MESSAGES, MESSAGE_TYPE_ICONS, ACTION_TYPE_ICONS } from './constants';

/**
 * Format agent status to display string
 */
export function formatAgentStatus(status: AgentStatus, taskName?: string): string {
	if (status === 'running' && taskName) {
		return `Running: ${taskName}`;
	}
	return AGENT_STATUS_MESSAGES[status] || status;
}

/**
 * Format task status to display string
 */
export function formatTaskStatus(status: TaskStatus): string {
	const statusMap: Record<TaskStatus, string> = {
		pending: 'Pending',
		approval_required: 'Approval required',
		approved: 'Approved',
		running: 'Running',
		completed: 'Completed',
		failed: 'Failed',
		paused: 'Paused',
		cancelled: 'Cancelled',
	};
	return statusMap[status] || status;
}

/**
 * Get status color class
 */
export function getStatusColor(status: AgentStatus | TaskStatus): string {
	const colorMap: Record<string, string> = {
		idle: 'text-gray-500',
		running: 'text-success',
		paused: 'text-warning',
		waiting_login: 'text-primary',
		error: 'text-error',
		pending: 'text-gray-500',
		approval_required: 'text-warning',
		approved: 'text-primary',
		cancelled: 'text-gray-400',
		completed: 'text-success',
		failed: 'text-error',
	};
	return colorMap[status] || 'text-gray-500';
}

/**
 * Get status background color class
 */
export function getStatusBgColor(status: AgentStatus | TaskStatus): string {
	const colorMap: Record<string, string> = {
		idle: 'bg-gray-500',
		running: 'bg-success',
		paused: 'bg-warning',
		waiting_login: 'bg-primary',
		error: 'bg-error',
		pending: 'bg-gray-500',
		approval_required: 'bg-warning',
		approved: 'bg-primary',
		cancelled: 'bg-border',
		completed: 'bg-success',
		failed: 'bg-error',
	};
	return colorMap[status] || 'bg-gray-500';
}

/**
 * Get message type icon
 */
export function getMessageIcon(type: MessageType): string {
	return MESSAGE_TYPE_ICONS[type] || '';
}

/**
 * Get action type icon
 */
export function getActionIcon(type: string): string {
	return ACTION_TYPE_ICONS[type] || '•';
}

/**
 * Format file size
 */
export function formatFileSize(bytes: number): string {
	if (bytes === 0) return '0 Bytes';

	const k = 1024;
	const sizes = ['Bytes', 'KB', 'MB', 'GB'];
	const i = Math.floor(Math.log(bytes) / Math.log(k));

	return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
}

/**
 * Format relative time
 */
export function formatRelativeTime(date: string | Date): string {
	const d = typeof date === 'string' ? new Date(date) : date;
	const now = new Date();
	const diff = now.getTime() - d.getTime();

	const seconds = Math.floor(diff / 1000);
	const minutes = Math.floor(seconds / 60);
	const hours = Math.floor(minutes / 60);
	const days = Math.floor(hours / 24);

	if (days > 0) return `${days}d ago`;
	if (hours > 0) return `${hours}h ago`;
	if (minutes > 0) return `${minutes}m ago`;
	if (seconds > 0) return `${seconds}s ago`;
	return 'just now';
}
