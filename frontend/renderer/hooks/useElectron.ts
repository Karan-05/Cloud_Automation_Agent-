import { useEffect, useState } from 'react';
import { electronBridge } from '@/services/electron-bridge';
import type { BackendStatus } from '@/types/electron';

export function useElectron() {
	const [isElectron, setIsElectron] = useState(false);
	const [backendStatus, setBackendStatus] = useState<BackendStatus>('starting');

	useEffect(() => {
		setIsElectron(electronBridge.isElectron());

		if (electronBridge.isElectron()) {
			electronBridge.onBackendStatusChange((status) => {
				setBackendStatus(status);
			});

			electronBridge.onAppReady(() => {
				console.log('Electron app ready');
			});
		}
	}, []);

	const updateBrowserBounds = async (rect: DOMRect) => {
		await electronBridge.updateBrowserBounds({
			x: rect.x,
			y: rect.y,
			width: rect.width,
			height: rect.height,
		});
	};

	const forwardClick = async (x: number, y: number) => {
		await electronBridge.forwardClick(x, y);
	};

	const quit = () => {
		electronBridge.quit();
	};

	return {
		isElectron,
		backendStatus,
		updateBrowserBounds,
		forwardClick,
		quit,
	};
}
