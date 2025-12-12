import { ipcMain, BrowserWindow } from 'electron';
import { updateBrowserViewBounds, forwardClickToBrowserView } from './browser-view';
import { Logger } from './utils/logger';

const logger = new Logger('IPC');

export function setupIPCHandlers(mainWindow: BrowserWindow): void {
	logger.info('Setting up IPC handlers');

	// Browser view bounds update
	ipcMain.handle('browser:update-bounds', async (_event, bounds: { x: number; y: number; width: number; height: number }) => {
		logger.debug('Updating browser bounds:', bounds);
		updateBrowserViewBounds(bounds);
	});

	// Forward click to browser
	ipcMain.handle('browser:forward-click', async (_event, x: number, y: number) => {
		logger.debug('Forwarding click:', x, y);
		forwardClickToBrowserView(x, y);
	});

	// App quit
	ipcMain.on('app:quit', () => {
		logger.info('Quit requested');
		mainWindow.close();
	});

	logger.info('IPC handlers ready');
}
