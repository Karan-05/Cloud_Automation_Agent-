'use client';

import React from 'react';
import { MessageList } from './MessageList';
import { CommandInput } from './CommandInput';

export function ChatPanel() {
	return (
		<div className="flex flex-col h-full bg-surface border-l border-border">
			<div className="p-4 border-b border-border">
				<h2 className="text-lg font-semibold text-text-primary">Chat</h2>
			</div>
			<MessageList />
			<CommandInput />
		</div>
	);
}
