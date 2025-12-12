'use client';

import React, { useState } from 'react';
import { useChat } from '@/hooks/useChat';
import { useAgentStatus } from '@/hooks/useAgentStatus';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';

export function CommandInput() {
	const [command, setCommand] = useState('');
	const { sendCommand, isLoading } = useChat();
	const { status, isPaused } = useAgentStatus();

	const handleSubmit = async (e: React.FormEvent) => {
		e.preventDefault();
		if (!command.trim() || isLoading) return;

		await sendCommand(command);
		setCommand('');
	};

	const handleKeyDown = (e: React.KeyboardEvent) => {
		if (e.key === 'Enter' && !e.shiftKey) {
			e.preventDefault();
			handleSubmit(e as unknown as React.FormEvent);
		}
	};

	const isDisabled = (status === 'running' && !isPaused) || isLoading;

	return (
		<form onSubmit={handleSubmit} className="p-4 border-t border-border">
			<div className="flex gap-2">
				<Input
					value={command}
					onChange={(e) => setCommand(e.target.value)}
					onKeyDown={handleKeyDown}
					placeholder="Enter a command..."
					disabled={isDisabled}
					className="flex-1"
				/>
				<Button
					type="submit"
					variant="primary"
					disabled={isDisabled || !command.trim()}
				>
					Send
				</Button>
			</div>
		</form>
	);
}
