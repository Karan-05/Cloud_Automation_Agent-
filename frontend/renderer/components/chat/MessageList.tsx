'use client';

import React, { useEffect, useRef } from 'react';
import { useChat } from '@/hooks/useChat';
import { ScrollArea } from '@/components/ui/ScrollArea';
import { MessageItem } from './MessageItem';
import { TypingIndicator } from './TypingIndicator';

export function MessageList() {
	const { messages, isLoading } = useChat();
	const scrollRef = useRef<HTMLDivElement>(null);

	useEffect(() => {
		// Auto-scroll to bottom when new messages arrive
		if (scrollRef.current) {
			scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
		}
	}, [messages]);

	return (
		<ScrollArea ref={scrollRef} className="flex-1 p-4 space-y-3">
			{messages.length === 0 && (
				<div className="flex items-center justify-center h-full">
					<p className="text-text-secondary text-sm">
						Ready! Enter a command to get started.
					</p>
				</div>
			)}
			{messages.map((message) => (
				<MessageItem key={message.id} message={message} />
			))}
			{isLoading && <TypingIndicator />}
		</ScrollArea>
	);
}
