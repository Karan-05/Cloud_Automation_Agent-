'use client';

import React from 'react';
import { useAgentStatus } from '@/hooks/useAgentStatus';
import { useTaskStore } from '@/stores/taskStore';
import { formatAgentStatus, getStatusColor } from '@/lib/formatters';

export function StatusIndicator() {
	const { status } = useAgentStatus();
	const { currentTask } = useTaskStore();

	const statusColor = getStatusColor(status);

	return (
		<div className="flex items-center gap-2">
			<div className={`w-2 h-2 rounded-full ${statusColor.replace('text-', 'bg-')}`} />
			<span className="text-sm text-text-secondary">
				{formatAgentStatus(status, currentTask?.command)}
			</span>
		</div>
	);
}
