'use client';

import React, { useState } from 'react';
import { formatTime } from '@/lib/utils';
import { getActionIcon } from '@/lib/formatters';

interface ActionMessageProps {
	content: string;
	timestamp: string;
	metadata?: Record<string, unknown>;
}

export function ActionMessage({ content, timestamp, metadata }: ActionMessageProps) {
	const [expanded, setExpanded] = useState(false);

	const actionType = metadata?.type as string || 'unknown';
	const actionIcon = getActionIcon(actionType);
	const success = metadata?.success !== false;

	return (
		<div
			className="p-3 rounded bg-[#2d2a1f] border-l-4 border-l-warning animate-slideUp cursor-pointer"
			onClick={() => setExpanded(!expanded)}
		>
			<div className="flex items-start gap-2">
				<span className="text-lg">{actionIcon}</span>
				<div className="flex-1 min-w-0">
					<div className="flex items-center gap-2">
						<p className="text-sm text-text-primary font-medium">
							{content}
						</p>
						{success ? (
							<span className="text-success text-xs">✓</span>
						) : (
							<span className="text-error text-xs">✕</span>
						)}
					</div>
					{expanded && metadata && (
						<pre className="mt-2 text-xs text-text-secondary bg-background p-2 rounded overflow-auto">
							{JSON.stringify(metadata, null, 2)}
						</pre>
					)}
					<span className="text-xs text-text-secondary mt-1 block">
						{formatTime(timestamp)}
					</span>
				</div>
			</div>
		</div>
	);
}
