import { useEffect, useState } from 'react';
import { websocketService } from '@/services/websocket';
import type { WebSocketEventType } from '@/types/websocket';

export function useWebSocket() {
	const [isConnected, setIsConnected] = useState(false);

	useEffect(() => {
		websocketService.connect();

		const handleConnect = () => setIsConnected(true);
		const handleDisconnect = () => setIsConnected(false);

		websocketService.on('heartbeat', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'connected' in data) {
				setIsConnected((data as { connected: boolean }).connected);
			}
		});

		return () => {
			websocketService.disconnect();
		};
	}, []);

	const subscribe = (event: WebSocketEventType, handler: (data: unknown) => void) => {
		websocketService.on(event, handler);
		return () => websocketService.off(event, handler);
	};

	const send = (event: string, data: unknown) => {
		websocketService.send(event, data);
	};

	const reconnect = () => {
		websocketService.reconnect();
	};

	return {
		isConnected,
		subscribe,
		send,
		reconnect,
	};
}
