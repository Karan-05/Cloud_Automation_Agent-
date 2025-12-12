import { app, BrowserWindow } from 'electron';
import { createMainWindow } from './window';
import { createBrowserView, destroyBrowserView } from './browser-view';
import { launchBackend, stopBackend } from './backend-launcher';
import { setupIPCHandlers } from './ipc-handlers';
import { Logger } from './utils/logger';

const logger = new Logger('Main');

let mainWindow: BrowserWindow | null = null;

async function initialize() {
	logger.info('Initializing application');

	try {
		// Launch backend first
		await launchBackend();

		// Create main window
		mainWindow = createMainWindow();

		// Set up IPC handlers
		setupIPCHandlers(mainWindow);

		// Create browser view
		createBrowserView(mainWindow);

		// Notify renderer that app is ready
		mainWindow.webContents.on('did-finish-load', () => {
			mainWindow?.webContents.send('app:ready');
			mainWindow?.webContents.send('backend:status', 'ready');
		});

		logger.info('Application initialized successfully');
	} catch (error) {
		logger.error('Failed to initialize application:', error);
		app.quit();
	}
}

// App event handlers
app.on('ready', () => {
	logger.info('App ready');
	initialize();
});

app.on('window-all-closed', () => {
	logger.info('All windows closed');
	if (process.platform !== 'darwin') {
		app.quit();
	}
});

app.on('activate', () => {
	logger.info('App activated');
	if (BrowserWindow.getAllWindows().length === 0) {
		initialize();
	}
});

app.on('before-quit', () => {
	logger.info('App quitting');
	destroyBrowserView();
	stopBackend();
});

app.on('will-quit', () => {
	logger.info('App will quit');
});

// Handle uncaught exceptions
process.on('uncaughtException', (error) => {
	logger.error('Uncaught exception:', error);
});

process.on('unhandledRejection', (error) => {
	logger.error('Unhandled rejection:', error);
});
