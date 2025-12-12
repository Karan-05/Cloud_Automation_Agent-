'use client';

import React from 'react';
import type { Task } from '@/types/task';
import { CardContent } from '@/components/ui/Card';
import { ScreenshotFlow } from './ScreenshotFlow';

interface TaskDetailProps {
	task: Task;
}

export function TaskDetail({ task }: TaskDetailProps) {
	return (
		<CardContent className="border-t border-border pt-4">
			<h4 className="text-sm font-semibold text-text-primary mb-2">Screenshots</h4>
			<ScreenshotFlow screenshots={task.screenshots} />
			{task.result && (
				<div className="mt-4">
					<h4 className="text-sm font-semibold text-text-primary mb-2">Result</h4>
					<p className="text-sm text-text-secondary">{task.result.message}</p>
				</div>
			)}
			{task.error && (
				<div className="mt-4">
					<h4 className="text-sm font-semibold text-error mb-2">Error</h4>
					<p className="text-sm text-error">{task.error}</p>
				</div>
			)}
		</CardContent>
	);
}
