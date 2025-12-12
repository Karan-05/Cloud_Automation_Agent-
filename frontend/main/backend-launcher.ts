import { spawn, ChildProcess } from 'child_process';
import { Logger } from './utils/logger';
import path from 'path';

const logger = new Logger('Backend');

let backendProcess: ChildProcess | null = null;
let restartAttempts = 0;
const MAX_RESTART_ATTEMPTS = 3;

export async function launchBackend(): Promise<void> {
	logger.info('Launching Django backend');

	// Find the backend directory
	// In production, this would be bundled with the app
	// In development, it's in the parent directory
	const backendPath = path.join(__dirname, '../../..', 'backend');
	const pythonExecutable = 'python3'; // or 'python' on Windows

	try {
		backendProcess = spawn(
			pythonExecutable,
			['manage.py', 'runserver', '8000'],
			{
				cwd: backendPath,
				stdio: 'pipe',
			}
		);

		backendProcess.stdout?.on('data', (data) => {
			logger.info(`STDOUT: ${data.toString().trim()}`);
		});

		backendProcess.stderr?.on('data', (data) => {
			logger.error(`STDERR: ${data.toString().trim()}`);
		});

		backendProcess.on('exit', (code) => {
			logger.warn(`Backend exited with code ${code}`);
			backendProcess = null;

			if (code !== 0 && restartAttempts < MAX_RESTART_ATTEMPTS) {
				restartAttempts++;
				logger.info(`Attempting restart (${restartAttempts}/${MAX_RESTART_ATTEMPTS})`);
				setTimeout(() => launchBackend(), 2000);
			}
		});

		backendProcess.on('error', (error) => {
			logger.error('Failed to start backend:', error);
		});

		// Wait for backend to be ready
		await waitForBackend();
		logger.info('Backend is ready');

	} catch (error) {
		logger.error('Error launching backend:', error);
		throw error;
	}
}

async function waitForBackend(): Promise<void> {
	const maxAttempts = 30;
	const delayMs = 1000;

	for (let i = 0; i < maxAttempts; i++) {
		try {
			const response = await fetch('http://localhost:8000/health');
			if (response.ok) {
				return;
			}
		} catch {
			// Backend not ready yet
		}
		await new Promise(resolve => setTimeout(resolve, delayMs));
	}

	throw new Error('Backend failed to start within timeout');
}

export function stopBackend(): void {
	if (backendProcess) {
		logger.info('Stopping backend');
		backendProcess.kill('SIGTERM');

		setTimeout(() => {
			if (backendProcess && !backendProcess.killed) {
				logger.warn('Force killing backend');
				backendProcess.kill('SIGKILL');
			}
		}, 5000);

		backendProcess = null;
	}
}
