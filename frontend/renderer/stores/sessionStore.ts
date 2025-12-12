import { create } from 'zustand';
import type { SessionState } from '@/types/session';

interface SessionStore extends SessionState {
	connect: () => void;
	disconnect: () => void;
	confirmLogin: () => void;
	setSessionId: (sessionId: string) => void;
	setRole: (role: string) => void;
	setUserName: (name: string) => void;
}

export const useSessionStore = create<SessionStore>((set) => ({
	isConnected: false,
	isLoggedIn: false,
	sessionId: null,
	role: 'analyst',
	userName: 'demo-user',

	connect: () => set({ isConnected: true }),

	disconnect: () =>
		set({
			isConnected: false,
			isLoggedIn: false,
			sessionId: null,
			role: 'analyst',
			userName: 'demo-user',
		}),

	confirmLogin: () => set({ isLoggedIn: true }),

	setSessionId: (sessionId) => set({ sessionId }),
	setRole: (role) => set({ role }),
	setUserName: (userName) => set({ userName }),
}));
