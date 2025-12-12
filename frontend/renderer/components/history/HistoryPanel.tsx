'use client';

import React, { useEffect, useState } from 'react';
import { useHistory } from '@/hooks/useHistory';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Spinner } from '@/components/ui/Spinner';
import { ScreenshotFlow } from './ScreenshotFlow';
import { formatDuration, formatTimestamp } from '@/lib/utils';
import { formatTaskStatus } from '@/lib/formatters';
import type { Task, TaskAction } from '@/types/task';
import { cn } from '@/lib/utils';
import { CapabilityResultCard } from '@/components/results/CapabilityResultCard';

export function HistoryPanel() {
	const {
		tasks,
		selectedTask,
		screenshots,
		loading,
		error,
		loadTasks,
		filters,
		applyFilters,
		loadTaskDetails,
	} = useHistory();
	const [activeTaskId, setActiveTaskId] = useState<string | null>(null);
	const capabilityOptions = Object.entries(HISTORY_TASK_TYPE_LABELS).map(([value, label]) => ({ value, label }));

	useEffect(() => {
		if (!selectedTask && tasks.length > 0) {
			const firstTask = tasks[0];
			setActiveTaskId(firstTask.id);
			loadTaskDetails(firstTask.id);
		}
	}, [tasks, selectedTask, loadTaskDetails]);

	const handleFilterChange = (type: 'status' | 'capability', value: string) => {
		const nextFilters = {
			...filters,
			[type]: value || undefined,
		};
		applyFilters(nextFilters);
	};

	const handleSelectTask = (taskId: string) => {
		setActiveTaskId(taskId);
		loadTaskDetails(taskId);
	};

	const planParams = selectedTask ? extractPlanParams(selectedTask.planContext) : {};
	const taskTypeLabel = selectedTask ? resolveTaskTypeLabel(selectedTask.taskType) : null;

	return (
		<div className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
			<Card className="border border-border/70 bg-surface/40">
				<CardHeader className="flex items-center justify-between">
					<div>
						<CardTitle>Recent Runs</CardTitle>
						<p className="text-sm text-text-secondary">Select a run to review details and evidence.</p>
					</div>
					<Button size="sm" variant="secondary" onClick={loadTasks} disabled={loading}>
						{loading ? 'Refreshing...' : 'Refresh'}
					</Button>
				</CardHeader>
				<CardContent className="overflow-auto">
					{error && (
						<div className="rounded border border-error/50 bg-error/10 px-3 py-2 text-sm text-error mb-4">
							{error}
						</div>
					)}
					<div className="mb-4 flex flex-wrap gap-3 text-sm">
						<select
							value={filters.status ?? ''}
							onChange={(event) => handleFilterChange('status', event.target.value)}
							className="rounded-md border border-border bg-surface px-3 py-2 text-white"
						>
							<option value="">All statuses</option>
							<option value="pending">Pending</option>
							<option value="approval_required">Approval Required</option>
							<option value="approved">Approved</option>
							<option value="running">Running</option>
							<option value="completed">Completed</option>
							<option value="failed">Failed</option>
						</select>
						<select
							value={filters.capability ?? ''}
							onChange={(event) => handleFilterChange('capability', event.target.value)}
							className="rounded-md border border-border bg-surface px-3 py-2 text-white"
						>
							<option value="">All capabilities</option>
							{capabilityOptions.map((option) => (
								<option key={option.value} value={option.value}>
									{option.label}
								</option>
							))}
						</select>
						<Button
							size="sm"
							variant="ghost"
							onClick={() => applyFilters({})}
						>
							Clear filters
						</Button>
					</div>
					<div className="min-w-full">
						<div className="grid grid-cols-[auto_1fr_auto] gap-4 border-b border-border/40 px-3 py-2 text-xs text-text-secondary uppercase tracking-wide">
							<span>Status</span>
							<span>Command</span>
							<span>Created</span>
						</div>
						{loading && tasks.length === 0 ? (
							<div className="flex items-center justify-center py-12">
								<Spinner size="lg" />
							</div>
						) : (
							tasks.map((task) => (
								<button
									key={task.id}
									onClick={() => handleSelectTask(task.id)}
									className={cn(
										'w-full border-b border-border/30 px-3 py-3 text-left transition hover:bg-surface/60',
										activeTaskId === task.id && 'bg-primary/5'
									)}
								>
									<div className="grid grid-cols-[auto_1fr_auto] gap-4 items-start">
										<div className="flex items-center gap-2">
											<Badge variant={getStatusBadgeVariant(task.status)}>
												{formatTaskStatus(task.status)}
											</Badge>
											<span className="text-xs text-text-secondary capitalize">{task.createdByRole}</span>
										</div>
										<div>
											<p className="text-sm text-white line-clamp-2">{task.command}</p>
											<p className="text-xs text-text-secondary mt-1">
												{resolveTaskTypeLabel(task.taskType) ?? 'Ad-hoc'} · Steps: {task.steps} · {task.duration ? `Duration ${formatDuration(task.duration)}` : 'Pending'}
											</p>
										</div>
										<span className="text-xs text-text-secondary">
											{formatTimestamp(task.createdAt)}
										</span>
									</div>
								</button>
							))
						)}
					</div>
				</CardContent>
			</Card>

			<Card className="border border-border/70 bg-surface/40">
				<CardHeader>
					<CardTitle>Run Details</CardTitle>
					{selectedTask && (
						<div className="flex flex-wrap gap-2 text-xs">
							<Badge variant={getStatusBadgeVariant(selectedTask.status)}>
								{formatTaskStatus(selectedTask.status)}
							</Badge>
							<Badge variant={selectedTask.isDryRun ? 'info' : 'success'}>
								{selectedTask.isDryRun ? 'Dry run' : 'Live'}
							</Badge>
						</div>
					)}
				</CardHeader>
				<CardContent className="space-y-4 text-sm text-text-secondary">
					{!selectedTask && (
						<p>Select a run from the list to view its evidence.</p>
					)}
					{selectedTask && (
						<>
							<div>
								<p className="text-xs text-text-secondary uppercase tracking-wide">Command</p>
								<p className="text-white">{selectedTask.command}</p>
								{selectedTask.isSupported === false && (
									<p className="mt-2 rounded border border-warning/40 bg-warning/10 px-3 py-2 text-xs text-warning">
										{selectedTask.unsupportedReason || 'This task is not automated yet.'}
									</p>
								)}
							</div>
							<div className="grid gap-2 sm:grid-cols-2">
								<Detail label="Role" value={selectedTask.createdByRole ?? '—'} />
								<Detail label="Created" value={formatTimestamp(selectedTask.createdAt)} />
								<Detail label="Completed" value={selectedTask.completedAt ? formatTimestamp(selectedTask.completedAt) : '—'} />
								<Detail label="Plan steps" value={selectedTask.steps.toString()} />
								<Detail label="Task type" value={taskTypeLabel ?? '—'} />
								<Detail label="Project" value={planParams.project_id ?? '—'} />
							</div>
							{selectedTask.planSteps && selectedTask.planSteps.length > 0 && (
								<div>
									<p className="text-xs text-text-secondary uppercase tracking-wide mb-1">Plan</p>
									<ol className="list-decimal pl-5 space-y-1 text-white">
										{selectedTask.planSteps.map((step) => (
											<li key={step}>{step}</li>
										))}
									</ol>
								</div>
							)}
							{selectedTask.actionLog && selectedTask.actionLog.length > 0 && (
								<div>
									<p className="text-xs text-text-secondary uppercase tracking-wide mb-2">Agent timeline</p>
									<CompactTimeline actions={selectedTask.actionLog} />
								</div>
							)}
							{selectedTask.result?.payload && (
								<CapabilityResultCard payload={selectedTask.result.payload} headline="Structured result" compact />
							)}
							<div>
								<p className="text-xs text-text-secondary uppercase tracking-wide mb-2">Screenshots</p>
								<ScreenshotFlow screenshots={screenshots.length > 0 ? screenshots : selectedTask.screenshots} />
							</div>
							{selectedTask.result && (
								<div>
									<p className="text-xs text-text-secondary uppercase tracking-wide mb-1">Result</p>
									<p className="text-white">{selectedTask.result.message}</p>
								</div>
							)}
							{selectedTask.error && (
								<div>
									<p className="text-xs text-error uppercase tracking-wide mb-1">Error</p>
									<p className="text-error">{selectedTask.error}</p>
								</div>
							)}
						</>
					)}
				</CardContent>
			</Card>
		</div>
	);
}

function getStatusBadgeVariant(status: Task['status']) {
	switch (status) {
		case 'completed':
			return 'success';
		case 'failed':
			return 'error';
	case 'approval_required':
		return 'warning';
	case 'approved':
		return 'info';
	case 'cancelled':
		return 'default';
	case 'running':
		return 'info';
	default:
		return 'default';
	}
}

interface DetailProps {
	label: string;
	value: string;
}

function Detail({ label, value }: DetailProps) {
	return (
		<div className="rounded border border-border/50 px-3 py-2">
			<p className="text-xs text-text-secondary uppercase">{label}</p>
			<p className="text-white">{value}</p>
		</div>
	);
}

interface CompactTimelineProps {
	actions: TaskAction[];
}

function CompactTimeline({ actions }: CompactTimelineProps) {
	return (
		<div className="space-y-2">
			{actions.map((action) => (
				<div key={action.step} className="rounded border border-border/50 px-3 py-2">
					<div className="flex items-center justify-between text-xs">
						<p className="text-white font-semibold">
							Step {action.step}: {action.title || 'Agent action'}
						</p>
						<span className="capitalize text-text-secondary">{action.status.replace('_', ' ')}</span>
					</div>
					{action.description && <p className="text-xs text-text-secondary mt-1">{action.description}</p>}
					<div className="mt-1 flex flex-wrap gap-3 text-[11px] text-text-secondary">
						{action.startedAt && <span>Started {formatTimestamp(action.startedAt)}</span>}
						{action.completedAt && <span>Ended {formatTimestamp(action.completedAt)}</span>}
					</div>
				</div>
			))}
		</div>
	);
}

const HISTORY_TASK_TYPE_LABELS: Record<string, string> = {
	list_vms: 'List VM instances',
	list_projects: 'List projects',
	list_service_accounts: 'List service accounts',
	check_bigquery_api: 'Check BigQuery API',
	show_iam_policies: 'Show IAM policies',
};

function resolveTaskTypeLabel(taskType?: string | null): string | null {
	if (!taskType) {
		return null;
	}
	return HISTORY_TASK_TYPE_LABELS[taskType] || taskType.replace(/_/g, ' ');
}

function extractPlanParams(planContext?: Record<string, unknown> | null): Record<string, string> {
	if (!planContext || typeof planContext !== 'object') {
		return {};
	}
	const params = (planContext as Record<string, unknown>)['parameters'];
	if (params && typeof params === 'object') {
		return params as Record<string, string>;
	}
	return {};
}
