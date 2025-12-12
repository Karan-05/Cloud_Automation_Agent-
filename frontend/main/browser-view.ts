import { BrowserView, BrowserWindow } from 'electron';
import { Logger } from './utils/logger';

const logger = new Logger('BrowserView');

let browserView: BrowserView | null = null;

export function createBrowserView(mainWindow: BrowserWindow): BrowserView {
	logger.info('Creating browser view');

	browserView = new BrowserView({
		webPreferences: {
			nodeIntegration: false,
			contextIsolation: true,
		},
	});

	mainWindow.setBrowserView(browserView);

	// Initial bounds (will be updated by renderer)
	const bounds = mainWindow.getBounds();
	browserView.setBounds({
		x: 0,
		y: 56, // Account for header
		width: Math.floor(bounds.width * 0.7),
		height: bounds.height - 56 - 48, // Account for header and control bar
	});

	browserView.setAutoResize({
		width: true,
		height: true,
	});

	// Navigate to Google Cloud Console
	browserView.webContents.loadURL('https://console.cloud.google.com');

	return browserView;
}

export function updateBrowserViewBounds(bounds: { x: number; y: number; width: number; height: number }): void {
	if (!browserView) {
		logger.warn('No browser view to update');
		return;
	}

	browserView.setBounds(bounds);
}

export function forwardClickToBrowserView(x: number, y: number): void {
	if (!browserView) {
		logger.warn('No browser view to forward click');
		return;
	}

	// The click is already forwarded by the browser view itself
	// This is just a placeholder for future click handling logic
	logger.debug(`Click at (${x}, ${y})`);
}

export function destroyBrowserView(): void {
	if (browserView) {
		logger.info('Destroying browser view');
		browserView = null;
	}
}
