export interface Session {
	id: string;
	isConnected: boolean;
	isLoggedIn: boolean;
	startedAt: string;
	lastActivityAt: string;
	role: string;
	userName: string;
	permissions?: Record<string, boolean>;
}

export interface SessionState {
	isConnected: boolean;
	isLoggedIn: boolean;
	sessionId: string | null;
	role: string;
	userName: string;
}
