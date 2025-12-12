import { contextBridge, ipcRenderer } from 'electron';

// Expose protected methods that allow the renderer process to use
// ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
	browser: {
		updateBounds: (rect: { x: number; y: number; width: number; height: number }) =>
			ipcRenderer.invoke('browser:update-bounds', rect),
		forwardClick: (x: number, y: number) =>
			ipcRenderer.invoke('browser:forward-click', x, y),
	},
	backend: {
		onStatusChange: (callback: (status: string) => void) => {
			ipcRenderer.on('backend:status', (_event, status) => callback(status));
		},
	},
	app: {
		onReady: (callback: () => void) => {
			ipcRenderer.on('app:ready', callback);
		},
		quit: () => ipcRenderer.send('app:quit'),
	},
});
