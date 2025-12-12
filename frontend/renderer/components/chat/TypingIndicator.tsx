'use client';

import React from 'react';

export function TypingIndicator() {
	return (
		<div className="flex items-center gap-2 p-3 bg-surface rounded">
			<span className="text-sm text-text-secondary">Agent is processing</span>
			<div className="flex gap-1">
				<span className="w-2 h-2 bg-text-secondary rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
				<span className="w-2 h-2 bg-text-secondary rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
				<span className="w-2 h-2 bg-text-secondary rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
			</div>
		</div>
	);
}
