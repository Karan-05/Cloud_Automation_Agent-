'use client';

import React from 'react';
import { Button } from '@/components/ui/Button';
import { useAgentStatus } from '@/hooks/useAgentStatus';

export function PlayPauseButton() {
	const { status, isPaused, pause, resume } = useAgentStatus();

	const handleClick = () => {
		if (isPaused) {
			resume();
		} else {
			pause();
		}
	};

	const canToggle = status === 'running' || isPaused;

	return (
		<Button
			variant={isPaused ? 'success' : 'warning'}
			size="sm"
			onClick={handleClick}
			disabled={!canToggle}
		>
			{isPaused ? '▶ Play' : '⏸ Pause'}
		</Button>
	);
}
