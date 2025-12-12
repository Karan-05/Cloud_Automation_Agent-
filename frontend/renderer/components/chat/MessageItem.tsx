'use client';

import React from 'react';
import { cn } from '@/lib/utils';
import { formatTime } from '@/lib/utils';
import { getMessageIcon } from '@/lib/formatters';
import type { ChatMessage } from '@/types/chat';
import { ThinkingMessage } from './ThinkingMessage';
import { ActionMessage } from './ActionMessage';
import { ErrorMessage } from './ErrorMessage';

interface MessageItemProps {
	message: ChatMessage;
}

export function MessageItem({ message }: MessageItemProps) {
	// Special rendering for specific message types
	if (message.type === 'agent_thinking') {
		return <ThinkingMessage content={message.content} timestamp={message.timestamp} />;
	}

	if (message.type === 'agent_action') {
		return <ActionMessage content={message.content} timestamp={message.timestamp} metadata={message.metadata} />;
	}

	if (message.type === 'error') {
		return <ErrorMessage content={message.content} timestamp={message.timestamp} />;
	}

	// Default message rendering
	const messageTypeStyles = {
		user_command: 'bg-[#1e3a5f] border-l-primary',
		agent_response: 'bg-[#1f2d1f] border-l-success',
		system: 'bg-surface border-l-border',
	};

	return (
		<div
			className={cn(
				'p-3 rounded border-l-4 animate-slideUp',
				messageTypeStyles[message.type as keyof typeof messageTypeStyles] || 'bg-surface border-l-border'
			)}
		>
			<div className="flex items-start gap-2">
				<span className="text-lg">{getMessageIcon(message.type)}</span>
				<div className="flex-1 min-w-0">
					<p className="text-sm text-text-primary whitespace-pre-wrap break-words">
						{message.content}
					</p>
					<span className="text-xs text-text-secondary mt-1 block">
						{formatTime(message.timestamp)}
					</span>
				</div>
			</div>
		</div>
	);
}
