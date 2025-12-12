import { useEffect } from 'react';
import { useChatStore } from '@/stores/chatStore';
import { useTaskStore } from '@/stores/taskStore';
import { useWebSocket } from './useWebSocket';
import { api } from '@/services/api';

export function useChat() {
	const { messages, isLoading } = useChatStore();
	const { subscribe } = useWebSocket();

	useEffect(() => {
		// Load initial message history
		loadInitialMessages();

		// Subscribe to real-time message updates
		const unsubThinking = subscribe('agent.thinking', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'content' in data) {
				useChatStore.getState().addMessage({
					type: 'agent_thinking',
					content: (data as { content: string }).content,
				});
			}
		});

		const unsubAction = subscribe('agent.action', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'description' in data) {
				useChatStore.getState().addMessage({
					type: 'agent_action',
					content: (data as { description: string }).description,
					metadata: data,
				});
			}
		});

		const unsubCompleted = subscribe('task.completed', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'message' in data) {
				useChatStore.getState().addMessage({
					type: 'agent_response',
					content: (data as { message: string }).message,
				});
			}
		});

		const unsubFailed = subscribe('task.failed', (data: unknown) => {
			if (typeof data === 'object' && data !== null && 'error' in data) {
				useChatStore.getState().addMessage({
					type: 'error',
					content: (data as { error: string }).error,
				});
			}
		});

		return () => {
			unsubThinking();
			unsubAction();
			unsubCompleted();
			unsubFailed();
		};
	}, [subscribe]);

	const loadInitialMessages = async () => {
		try {
			const messages = await api.chat.getMessages();
			useChatStore.getState().loadHistory(messages);
		} catch (error) {
			console.error('Failed to load messages:', error);
		}
	};

	const sendCommand = async (text: string) => {
		if (!text.trim()) return;

		// Add user message to chat
		useChatStore.getState().addMessage({
			type: 'user_command',
			content: text,
		});

		// Set loading state
		useChatStore.getState().setLoading(true);

		try {
			// Submit task to backend
			const task = await api.tasks.submit(text);
			useTaskStore.getState().setCurrentTask(task);
		} catch (error) {
			console.error('Failed to submit task:', error);
			useChatStore.getState().addMessage({
				type: 'error',
				content: error instanceof Error ? error.message : 'Failed to submit command',
			});
		} finally {
			useChatStore.getState().setLoading(false);
		}
	};

	return {
		messages,
		isLoading,
		sendCommand,
	};
}
