// API Configuration
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
export const WS_BASE_URL = process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000';

// WebSocket Configuration
export const WS_RECONNECT_INTERVAL = 3000;
export const WS_MAX_RECONNECT_ATTEMPTS = 10;
export const WS_HEARTBEAT_INTERVAL = 30000;

// UI Configuration
export const BROWSER_AREA_WIDTH_PERCENT = 70;
export const CHAT_PANEL_WIDTH_PERCENT = 30;
export const MIN_CHAT_WIDTH_PX = 300;
export const TAB_BAR_HEIGHT_PX = 40;
export const CONTROL_BAR_HEIGHT_PX = 48;
export const MESSAGE_PADDING_PX = 12;
export const BORDER_RADIUS_CARD = 8;
export const BORDER_RADIUS_BUTTON = 4;

// Chat Configuration
export const MAX_MESSAGE_HISTORY = 500;
export const MESSAGE_VIRTUAL_SCROLL_THRESHOLD = 100;

// Task Configuration
export const MAX_TASK_HISTORY = 100;

// Agent Status Messages
export const AGENT_STATUS_MESSAGES: Record<string, string> = {
	idle: 'Ready',
	running: 'Running',
	paused: 'Paused',
	waiting_login: 'Waiting for login',
	error: 'Error occurred',
};

// Message Type Icons
export const MESSAGE_TYPE_ICONS: Record<string, string> = {
	user_command: '👤',
	agent_thinking: '🤔',
	agent_action: '⚡',
	agent_response: '🤖',
	system: 'ℹ️',
	error: '❌',
};

// Action Type Icons
export const ACTION_TYPE_ICONS: Record<string, string> = {
	click: '👆',
	type: '⌨️',
	navigate: '🧭',
	scroll: '📜',
	extract: '📋',
	wait: '⏱️',
};
