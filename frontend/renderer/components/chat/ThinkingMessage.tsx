'use client';

import React from 'react';
import { formatTime } from '@/lib/utils';

interface ThinkingMessageProps {
	content: string;
	timestamp: string;
}

export function ThinkingMessage({ content, timestamp }: ThinkingMessageProps) {
	return (
		<div className="p-3 rounded bg-[#1f1f1f] animate-slideUp">
			<div className="flex items-start gap-2">
				<span className="text-lg">🤔</span>
				<div className="flex-1 min-w-0">
					<p className="text-sm text-text-secondary italic whitespace-pre-wrap break-words">
						{content}
						<span className="inline-block animate-pulse-slow ml-1">...</span>
					</p>
					<span className="text-xs text-text-tertiary mt-1 block">
						{formatTime(timestamp)}
					</span>
				</div>
			</div>
		</div>
	);
}
