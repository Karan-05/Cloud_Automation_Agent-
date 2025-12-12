import { app } from 'electron';
import path from 'path';

export function getAppPath(): string {
	return app.getAppPath();
}

export function getUserDataPath(): string {
	return app.getPath('userData');
}

export function getRendererPath(): string {
	if (process.env.NODE_ENV === 'development') {
		return 'http://localhost:3000';
	}
	return path.join(__dirname, '../.next/server/app/index.html');
}

export function getPreloadPath(): string {
	return path.join(__dirname, 'preload.js');
}
