'use client';

import React from 'react';
import Link from 'next/link';
import { useAgentStatus } from '@/hooks/useAgentStatus';
import { useTaskStore } from '@/stores/taskStore';
import { Button } from '@/components/ui/Button';
import { formatAgentStatus } from '@/lib/formatters';
import { getStatusColor } from '@/lib/formatters';

export function ControlBar() {
	const { status, isPaused, pause, resume } = useAgentStatus();
	const { currentTask } = useTaskStore();

	const handlePlayPause = () => {
		if (isPaused) {
			resume();
		} else {
			pause();
		}
	};

	const canTogglePlayPause = status === 'running' || isPaused;

	return (
		<div className="h-12 bg-surface border-t border-border flex items-center justify-between px-6">
			<div className="flex items-center gap-4">
				<Button
					size="sm"
					variant={isPaused ? 'success' : 'warning'}
					onClick={handlePlayPause}
					disabled={!canTogglePlayPause}
				>
					{isPaused ? '▶ Play' : '⏸ Pause'}
				</Button>

				<div className="flex items-center gap-2">
					<div className={`w-2 h-2 rounded-full ${getStatusColor(status).replace('text-', 'bg-')}`} />
					<span className="text-sm text-text-secondary">
						{formatAgentStatus(status, currentTask?.command)}
					</span>
				</div>
			</div>

			<div className="flex items-center gap-4">
				<Link href="/history">
					<Button size="sm" variant="ghost">
						📋 History
					</Button>
				</Link>
			</div>
		</div>
	);
}
