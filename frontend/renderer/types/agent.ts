export type AgentStatus = 'idle' | 'running' | 'paused' | 'waiting_login' | 'error';

export interface AgentState {
	status: AgentStatus;
	isPaused: boolean;
	currentAction: string | null;
	thinking: string | null;
}

export interface AgentAction {
	id: string;
	type: 'click' | 'type' | 'navigate' | 'scroll' | 'extract' | 'wait';
	description: string;
	target?: string;
	value?: string;
	timestamp: string;
	success: boolean;
	error?: string;
}

export interface AgentThinking {
	id: string;
	content: string;
	timestamp: string;
}
