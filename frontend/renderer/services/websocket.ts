import {
	WS_BASE_URL,
	WS_RECONNECT_INTERVAL,
	WS_MAX_RECONNECT_ATTEMPTS,
	WS_HEARTBEAT_INTERVAL,
} from '@/lib/constants';
import type { WebSocketEventType, WebSocketMessage } from '@/types/websocket';

type EventHandler = (data: unknown) => void;

class WebSocketService {
	private socket: WebSocket | null = null;
	private reconnectAttempts = 0;
	private handlers: Map<WebSocketEventType, Set<EventHandler>> = new Map();
	private heartbeatInterval: NodeJS.Timeout | null = null;
	private reconnectTimeout: NodeJS.Timeout | null = null;

	connect(): void {
		if (this.socket?.readyState === WebSocket.OPEN) return;

		// Build WebSocket URL - replace http with ws
		const wsUrl = `${WS_BASE_URL.replace('http', 'ws')}/ws/agent/`;

		try {
			this.socket = new WebSocket(wsUrl);
			this.setupEventListeners();
		} catch (error) {
			console.error('WebSocket connection error:', error);
			this.scheduleReconnect();
		}
	}

	disconnect(): void {
		this.stopHeartbeat();

		if (this.reconnectTimeout) {
			clearTimeout(this.reconnectTimeout);
			this.reconnectTimeout = null;
		}

		if (this.socket) {
			this.socket.close();
			this.socket = null;
		}
		this.reconnectAttempts = 0;
	}

	isConnected(): boolean {
		return this.socket?.readyState === WebSocket.OPEN;
	}

	on(event: WebSocketEventType, handler: EventHandler): void {
		if (!this.handlers.has(event)) {
			this.handlers.set(event, new Set());
		}
		this.handlers.get(event)!.add(handler);
	}

	off(event: WebSocketEventType, handler: EventHandler): void {
		const eventHandlers = this.handlers.get(event);
		if (eventHandlers) {
			eventHandlers.delete(handler);
		}
	}

	send(messageType: string, payload: unknown = {}): void {
		if (!this.isConnected()) {
			console.warn('WebSocket not connected. Cannot send message.');
			return;
		}

		try {
			const message = {
				type: messageType,
				payload: payload,
			};
			this.socket!.send(JSON.stringify(message));
		} catch (error) {
			console.error('Failed to send WebSocket message:', error);
		}
	}

	private setupEventListeners(): void {
		if (!this.socket) return;

		this.socket.onopen = () => {
			console.log('WebSocket connected');
			this.reconnectAttempts = 0;
			this.notifyHandlers('heartbeat', { connected: true });
			this.startHeartbeat();
		};

		this.socket.onclose = (event) => {
			console.log('WebSocket disconnected', event.code, event.reason);
			this.stopHeartbeat();
			this.notifyHandlers('heartbeat', { connected: false });
			this.scheduleReconnect();
		};

		this.socket.onerror = (error) => {
			console.error('WebSocket error:', error);
			this.reconnectAttempts++;
		};

		this.socket.onmessage = (event) => {
			try {
				const data = JSON.parse(event.data);
				const messageType = data.type as WebSocketEventType;
				const payload = data.payload;

				// Notify all handlers for this event type
				this.notifyHandlers(messageType, payload);
			} catch (error) {
				console.error('Failed to parse WebSocket message:', error);
			}
		};
	}

	private notifyHandlers(event: WebSocketEventType, data: unknown): void {
		const eventHandlers = this.handlers.get(event);
		if (eventHandlers) {
			eventHandlers.forEach((handler) => {
				try {
					handler(data);
				} catch (error) {
					console.error(`Error in handler for event ${event}:`, error);
				}
			});
		}
	}

	private startHeartbeat(): void {
		this.stopHeartbeat(); // Clear any existing interval

		this.heartbeatInterval = setInterval(() => {
			if (this.isConnected()) {
				this.send('heartbeat', { timestamp: new Date().toISOString() });
			}
		}, WS_HEARTBEAT_INTERVAL);
	}

	private stopHeartbeat(): void {
		if (this.heartbeatInterval) {
			clearInterval(this.heartbeatInterval);
			this.heartbeatInterval = null;
		}
	}

	private scheduleReconnect(): void {
		if (this.reconnectAttempts >= WS_MAX_RECONNECT_ATTEMPTS) {
			console.error('Max WebSocket reconnect attempts reached');
			return;
		}

		if (this.reconnectTimeout) {
			clearTimeout(this.reconnectTimeout);
		}

		this.reconnectTimeout = setTimeout(() => {
			console.log(`Attempting to reconnect (${this.reconnectAttempts + 1}/${WS_MAX_RECONNECT_ATTEMPTS})...`);
			this.reconnectAttempts++;
			this.connect();
		}, WS_RECONNECT_INTERVAL);
	}

	reconnect(): void {
		this.disconnect();
		setTimeout(() => this.connect(), 1000);
	}
}

export const websocketService = new WebSocketService();
