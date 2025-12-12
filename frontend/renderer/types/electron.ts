export interface ElectronAPI {
	browser: {
		updateBounds: (rect: BrowserBounds) => Promise<void>;
		forwardClick: (x: number, y: number) => Promise<void>;
	};
	backend: {
		onStatusChange: (callback: (status: BackendStatus) => void) => void;
	};
	app: {
		onReady: (callback: () => void) => void;
		quit: () => void;
	};
}

export interface BrowserBounds {
	x: number;
	y: number;
	width: number;
	height: number;
}

export type BackendStatus = 'starting' | 'ready' | 'error' | 'stopped';

declare global {
	interface Window {
		electronAPI?: ElectronAPI;
	}
}

export {};
