import type { BrowserBounds, BackendStatus, ElectronAPI } from '@/types/electron';

class ElectronBridge {
	private get api(): ElectronAPI | undefined {
		return typeof window !== 'undefined' ? window.electronAPI : undefined;
	}

	isElectron(): boolean {
		return this.api !== undefined;
	}

	// Browser control methods
	async updateBrowserBounds(rect: BrowserBounds): Promise<void> {
		if (!this.api) {
			console.warn('Electron API not available');
			return;
		}
		await this.api.browser.updateBounds(rect);
	}

	async forwardClick(x: number, y: number): Promise<void> {
		if (!this.api) {
			console.warn('Electron API not available');
			return;
		}
		await this.api.browser.forwardClick(x, y);
	}

	// Backend status methods
	onBackendReady(callback: () => void): void {
		if (!this.api) return;
		this.api.backend.onStatusChange((status: BackendStatus) => {
			if (status === 'ready') {
				callback();
			}
		});
	}

	onBackendStatusChange(callback: (status: BackendStatus) => void): void {
		if (!this.api) return;
		this.api.backend.onStatusChange(callback);
	}

	// App lifecycle methods
	onAppReady(callback: () => void): void {
		if (!this.api) return;
		this.api.app.onReady(callback);
	}

	quit(): void {
		if (!this.api) return;
		this.api.app.quit();
	}
}

export const electronBridge = new ElectronBridge();
