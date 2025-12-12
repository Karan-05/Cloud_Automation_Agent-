'use client';

import React from 'react';
import { formatTime } from '@/lib/utils';

interface ErrorMessageProps {
	content: string;
	timestamp: string;
}

export function ErrorMessage({ content, timestamp }: ErrorMessageProps) {
	return (
		<div className="p-3 rounded bg-[#2d1f1f] border-l-4 border-l-error animate-slideUp">
			<div className="flex items-start gap-2">
				<span className="text-lg">❌</span>
				<div className="flex-1 min-w-0">
					<p className="text-sm text-text-primary font-medium">Error</p>
					<p className="text-sm text-error mt-1 whitespace-pre-wrap break-words">
						{content}
					</p>
					<span className="text-xs text-text-secondary mt-1 block">
						{formatTime(timestamp)}
					</span>
				</div>
			</div>
		</div>
	);
}
