'use client';

import React from 'react';
import { ScrollArea } from '@/components/ui/ScrollArea';

interface LogViewerProps {
	logs: string[];
}

export function LogViewer({ logs }: LogViewerProps) {
	return (
		<ScrollArea className="h-64 bg-background rounded border border-border p-4">
			<pre className="text-xs text-text-secondary font-mono">
				{logs.length === 0 ? 'No logs available' : logs.join('\n')}
			</pre>
		</ScrollArea>
	);
}
