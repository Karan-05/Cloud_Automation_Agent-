export type MessageType =
	| 'user_command'
	| 'agent_thinking'
	| 'agent_action'
	| 'agent_response'
	| 'system'
	| 'error';

export interface ChatMessage {
	id: string;
	type: MessageType;
	content: string;
	timestamp: string;
	metadata?: Record<string, unknown>;
}

export interface ChatState {
	messages: ChatMessage[];
	isLoading: boolean;
}
