import { useEffect } from 'react';
import { useAgentStore } from '@/stores/agentStore';
import { useWebSocket } from './useWebSocket';
import { api } from '@/services/api';
import type { AgentStatus } from '@/types/agent';

export function useAgentStatus() {
	const { status, isPaused, thinking, currentAction } = useAgentStore();
	const { subscribe } = useWebSocket();

	useEffect(() => {
		// Subscribe to agent status changes
		const unsubStatus = subscribe('agent.status_change', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'status' in data) {
				useAgentStore.getState().setStatus((data as { status: AgentStatus }).status);
			}
		});

		// Subscribe to agent thinking updates
		const unsubThinking = subscribe('agent.thinking', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'content' in data) {
				useAgentStore.getState().setThinking((data as { content: string }).content);
			}
		});

		// Subscribe to agent actions
		const unsubAction = subscribe('agent.action', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'description' in data) {
				useAgentStore.getState().setCurrentAction((data as { description: string }).description);
			}
		});

		return () => {
			unsubStatus();
			unsubThinking();
			unsubAction();
		};
	}, [subscribe]);

	const pause = async () => {
		useAgentStore.getState().pause();
		// Send pause request to backend via API
		// This would need the current task ID
	};

	const resume = async () => {
		useAgentStore.getState().resume();
		// Send resume request to backend via API
		// This would need the current task ID
	};

	return {
		status,
		isPaused,
		thinking,
		currentAction,
		pause,
		resume,
	};
}
