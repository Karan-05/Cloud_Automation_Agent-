export class Logger {
	private prefix: string;

	constructor(prefix: string) {
		this.prefix = prefix;
	}

	info(...args: unknown[]): void {
		console.log(`[${this.prefix}]`, ...args);
	}

	error(...args: unknown[]): void {
		console.error(`[${this.prefix}]`, ...args);
	}

	warn(...args: unknown[]): void {
		console.warn(`[${this.prefix}]`, ...args);
	}

	debug(...args: unknown[]): void {
		if (process.env.NODE_ENV === 'development') {
			console.debug(`[${this.prefix}]`, ...args);
		}
	}
}
