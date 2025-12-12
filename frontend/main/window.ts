import { BrowserWindow } from 'electron';
import { getRendererPath, getPreloadPath } from './utils/paths';
import { Logger } from './utils/logger';

const logger = new Logger('Window');

export function createMainWindow(): BrowserWindow {
	logger.info('Creating main window');

	const mainWindow = new BrowserWindow({
		width: 1400,
		height: 900,
		minWidth: 1200,
		minHeight: 700,
		webPreferences: {
			preload: getPreloadPath(),
			nodeIntegration: false,
			contextIsolation: true,
			webSecurity: true,
		},
		backgroundColor: '#0f0f0f',
		show: false,
	});

	// Load renderer
	const rendererUrl = getRendererPath();
	logger.info('Loading renderer from:', rendererUrl);

	if (process.env.NODE_ENV === 'development') {
		mainWindow.loadURL(rendererUrl);
		mainWindow.webContents.openDevTools();
	} else {
		mainWindow.loadFile(rendererUrl);
	}

	// Show window when ready
	mainWindow.once('ready-to-show', () => {
		logger.info('Window ready to show');
		mainWindow.show();
	});

	// Window event handlers
	mainWindow.on('closed', () => {
		logger.info('Window closed');
	});

	return mainWindow;
}
