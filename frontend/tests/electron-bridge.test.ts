import { electronBridge } from '@/services/electron-bridge';

describe('electronBridge', () => {
	afterEach(() => {
		delete (window as any).electronAPI;
	});

	it('detects when running outside Electron', () => {
		expect(electronBridge.isElectron()).toBe(false);
	});

	it('proxies browser commands when API exists', async () => {
		const updateBounds = vi.fn().mockResolvedValue(undefined);
		const forwardClick = vi.fn().mockResolvedValue(undefined);
		const onStatusChange = vi.fn();
		const onReady = vi.fn();
		const quit = vi.fn();

		(window as any).electronAPI = {
			browser: {
				updateBounds,
				forwardClick,
			},
			backend: {
				onStatusChange,
			},
			app: {
				onReady,
				quit,
			},
		};

		expect(electronBridge.isElectron()).toBe(true);

		await electronBridge.updateBrowserBounds({ x: 0, y: 0, width: 10, height: 10 });
		await electronBridge.forwardClick(5, 5);
		electronBridge.onBackendStatusChange(() => {});
		electronBridge.onAppReady(() => {});
		electronBridge.quit();

		expect(updateBounds).toHaveBeenCalledWith({ x: 0, y: 0, width: 10, height: 10 });
		expect(forwardClick).toHaveBeenCalledWith(5, 5);
		expect(onStatusChange).toHaveBeenCalled();
		expect(onReady).toHaveBeenCalled();
		expect(quit).toHaveBeenCalled();
	});
});
