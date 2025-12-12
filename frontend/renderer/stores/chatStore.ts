import { create } from 'zustand';
import type { ChatMessage, ChatState } from '@/types/chat';
import { generateId } from '@/lib/utils';
import { MAX_MESSAGE_HISTORY } from '@/lib/constants';

interface ChatStore extends ChatState {
	addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
	updateMessage: (id: string, data: Partial<ChatMessage>) => void;
	loadHistory: (messages: ChatMessage[]) => void;
	clearMessages: () => void;
	setLoading: (isLoading: boolean) => void;
}

export const useChatStore = create<ChatStore>((set) => ({
	messages: [],
	isLoading: false,

	addMessage: (message) =>
		set((state) => {
			const newMessage: ChatMessage = {
				...message,
				id: generateId(),
				timestamp: new Date().toISOString(),
			};

			const messages = [...state.messages, newMessage];

			// Limit message history
			if (messages.length > MAX_MESSAGE_HISTORY) {
				return {
					messages: messages.slice(messages.length - MAX_MESSAGE_HISTORY),
				};
			}

			return { messages };
		}),

	updateMessage: (id, data) =>
		set((state) => ({
			messages: state.messages.map((msg) =>
				msg.id === id ? { ...msg, ...data } : msg
			),
		})),

	loadHistory: (messages) => set({ messages }),

	clearMessages: () => set({ messages: [] }),

	setLoading: (isLoading) => set({ isLoading }),
}));
