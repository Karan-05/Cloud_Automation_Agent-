'use client';

import React, { useState } from 'react';
import type { Task } from '@/types/task';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { formatTaskStatus, getStatusColor } from '@/lib/formatters';
import { formatDuration, formatTimestamp } from '@/lib/utils';
import { TaskDetail } from './TaskDetail';

interface TaskCardProps {
	task: Task;
}

export function TaskCard({ task }: TaskCardProps) {
	const [expanded, setExpanded] = useState(false);

	const statusVariant = task.status === 'completed' ? 'success' : task.status === 'failed' ? 'error' : 'default';

	return (
		<Card>
			<CardHeader>
				<div className="flex items-start justify-between">
					<div className="flex-1">
						<CardTitle className="text-base">{task.command}</CardTitle>
						<div className="flex items-center gap-2 mt-2">
							<Badge variant={statusVariant}>
								{formatTaskStatus(task.status)}
							</Badge>
							{task.duration && (
								<span className="text-xs text-text-secondary">
									Duration: {formatDuration(task.duration)}
								</span>
							)}
							<span className="text-xs text-text-secondary">
								Steps: {task.steps}
							</span>
						</div>
					</div>
					<span className="text-xs text-text-secondary">
						{formatTimestamp(task.createdAt)}
					</span>
				</div>
			</CardHeader>
			{task.screenshots.length > 0 && (
				<CardContent>
					<div className="flex gap-2 overflow-x-auto">
						{task.screenshots.slice(0, 4).map((screenshot) => (
							<img
								key={screenshot.id}
								src={screenshot.url}
								alt={screenshot.caption}
								className="h-16 w-auto rounded border border-border"
							/>
						))}
						{task.screenshots.length > 4 && (
							<div className="h-16 w-16 flex items-center justify-center bg-surface rounded border border-border text-xs text-text-secondary">
								+{task.screenshots.length - 4}
							</div>
						)}
					</div>
					<Button
						size="sm"
						variant="ghost"
						onClick={() => setExpanded(!expanded)}
						className="mt-2"
					>
						{expanded ? 'Hide Details' : 'View Details'}
					</Button>
				</CardContent>
			)}
			{expanded && <TaskDetail task={task} />}
		</Card>
	);
}
