import { create } from 'zustand';
import type { AgentStatus, AgentState } from '@/types/agent';

interface AgentStore extends AgentState {
	setStatus: (status: AgentStatus) => void;
	pause: () => void;
	resume: () => void;
	setThinking: (thinking: string) => void;
	clearThinking: () => void;
	setCurrentAction: (action: string | null) => void;
}

export const useAgentStore = create<AgentStore>((set) => ({
	status: 'idle',
	isPaused: false,
	currentAction: null,
	thinking: null,

	setStatus: (status) => set({ status }),

	pause: () => set({ isPaused: true, status: 'paused' }),

	resume: () => set({ isPaused: false, status: 'running' }),

	setThinking: (thinking) => set({ thinking }),

	clearThinking: () => set({ thinking: null }),

	setCurrentAction: (currentAction) => set({ currentAction }),
}));
