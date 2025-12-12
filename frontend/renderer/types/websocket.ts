export type WebSocketEventType =
	| 'agent.thinking'
	| 'agent.action'
	| 'agent.action_result'
	| 'agent.navigation'
	| 'agent.error'
	| 'agent.status_change'
	| 'task.started'
	| 'task.completed'
	| 'task.failed'
	| 'task.paused'
	| 'task.resumed'
	| 'screenshot.captured'
	| 'browser.ready'
	| 'session.login_required'
	| 'session.login_complete'
	| 'success'
	| 'error'
	| 'heartbeat';

export interface WebSocketMessage {
	event: WebSocketEventType;
	data: unknown;
	timestamp: string;
}

export interface WebSocketState {
	isConnected: boolean;
	reconnecting: boolean;
	error: string | null;
}
