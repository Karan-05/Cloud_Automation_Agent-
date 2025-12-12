'use client';

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { ProductHeader } from './components/ProductHeader';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/Card';
import { Spinner } from '@/components/ui/Spinner';
import { api } from '@/services/api';
import type { Session } from '@/types/session';
import type { Screenshot, Task, TaskStatus, TaskComment, TaskAction } from '@/types/task';
import { useSessionStore } from '@/stores/sessionStore';
import { cn, formatTimestamp } from '@/lib/utils';
import { CapabilityResultCard } from '@/components/results/CapabilityResultCard';

const WIZARD_STEPS = ['Submit', 'Review', 'Login', 'Run'] as const;

const STEP_METADATA = [
	{ title: 'Submit', description: 'Describe the desired cloud change.', icon: '📝' },
	{ title: 'Review', description: 'Validate the generated plan & guardrails.', icon: '✅' },
	{ title: 'Login', description: 'Confirm console access for the agent.', icon: '🔐' },
	{ title: 'Run', description: 'Monitor execution, evidence, and comments.', icon: '🚀' },
];

const TASK_TEMPLATES = [
	{
		id: 'vms',
		label: 'Inventory Compute Engine VMs',
		command: 'List the Compute Engine VM instances running in project core-infra in zone us-central1-a.',
		context: 'Daily capacity check for the core-infra project.',
	},
	{
		id: 'projects',
		label: 'List accessible projects',
		command: 'List the GCP projects available to my account for audit evidence.',
		context: 'Quarterly governance review of available environments.',
	},
	{
		id: 'bigquery-api',
		label: 'Check BigQuery API',
		command: 'Check if the BigQuery API is enabled for project analytics-prod.',
		context: 'Data science requested confirmation before launching new jobs.',
	},
	{
		id: 'service-accounts',
		label: 'Service account roster',
		command: 'List the service accounts configured in project payments-sandbox.',
		context: 'Access review for payments-sandbox environment.',
	},
];

const SUPPORTED_CAPABILITIES = [
	'Inventory Compute Engine VM instances',
	'List accessible GCP projects',
	'List service accounts for a project',
	'Check if the BigQuery API is enabled',
];

type MetricsSummary = {
	total_tasks: number;
	pending_tasks: number;
	running_tasks: number;
	completed_tasks: number;
	failed_tasks: number;
	roles: Record<string, number>;
};

const AGENT_MODE = (process.env.NEXT_PUBLIC_AGENT_MODE || 'mock').toLowerCase();
const MODE_LABEL = AGENT_MODE === 'mock' ? 'Mock Mode' : AGENT_MODE === 'live' ? 'Live Agent' : AGENT_MODE;
const MODE_DESCRIPTION = AGENT_MODE === 'mock'
	? 'Sandboxed agent emitting realistic evidence for demos.'
	: 'Connected to a real browser session.';
const IS_MOCK_MODE = AGENT_MODE === 'mock';

const SENSITIVE_KEYWORDS = ['delete', 'remove', 'disable', 'terminate', 'shutdown'];

export default function HomePage() {
	const { role, userName, setRole, setUserName, setSessionId } = useSessionStore();
	const [session, setSession] = useState<Session | null>(null);
	const [command, setCommand] = useState('');
	const [selectedTemplate, setSelectedTemplate] = useState('');
	const [task, setTask] = useState<Task | null>(null);
	const [currentStep, setCurrentStep] = useState(0);
	const [isSubmitting, setIsSubmitting] = useState(false);
	const [statusMessage, setStatusMessage] = useState('');
	const [taskStatus, setTaskStatus] = useState<TaskStatus | null>(null);
	const [screenshots, setScreenshots] = useState<Screenshot[]>([]);
	const [loginStatus, setLoginStatus] = useState<'unknown' | 'pending' | 'confirmed'>('unknown');
	const [error, setError] = useState<string | null>(null);
	const [isDryRun, setIsDryRun] = useState(true);
	const [businessSummary, setBusinessSummary] = useState('');
	const [comments, setComments] = useState<TaskComment[]>([]);
	const [newComment, setNewComment] = useState('');
	const [metrics, setMetrics] = useState<MetricsSummary | null>(null);
	const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
	const [isFetchingEvidence, setIsFetchingEvidence] = useState(false);
	const [isApproving, setIsApproving] = useState(false);
	const [isBackendOnline, setIsBackendOnline] = useState(true);
	const [hasCheckedHealth, setHasCheckedHealth] = useState(false);
	const pollRef = useRef<NodeJS.Timeout | null>(null);

	const ensureBackendHealth = useCallback(async () => {
		try {
			await api.health.check();
			setIsBackendOnline(true);
			return true;
		} catch (err) {
			console.error('Backend health check failed', err);
			setIsBackendOnline(false);
			setError('Backend unreachable. Start the Django backend (port 8000) and retry.');
			return false;
		} finally {
			setHasCheckedHealth(true);
		}
	}, []);

	const loadMetrics = useCallback(async () => {
		if (!isBackendOnline) return;
		try {
			const data = await api.audit.getMetrics();
			setMetrics(data);
		} catch (err) {
			console.error('Failed to load metrics', err);
		}
	}, [isBackendOnline]);

	const loadAuditLogs = useCallback(async () => {
		if (!isBackendOnline) return;
		try {
			const data = await api.audit.getLogs();
			setAuditLogs(data.slice(0, 6));
		} catch (err) {
			console.error('Failed to load audit logs', err);
		}
	}, [isBackendOnline]);

	const bootstrap = useCallback(async () => {
		const healthy = await ensureBackendHealth();
		if (!healthy) return;
		try {
			let existingSession = await api.sessions.current();
			if (!existingSession) {
				existingSession = await api.sessions.start({ userName, userRole: role });
			}
			setSession(existingSession);
			setSessionId(existingSession.id);
			setRole(existingSession.role);
			setUserName(existingSession.userName);

			const login = await api.sessions.loginStatus();
			setLoginStatus(login.is_logged_in ? 'confirmed' : 'pending');

			await Promise.all([loadMetrics(), loadAuditLogs()]);
			setError(null);
		} catch (err) {
			console.error('Failed to bootstrap session', err);
			setError('Unable to load session. Check backend logs for details.');
		}
	}, [ensureBackendHealth, role, userName, setRole, setSessionId, setUserName, loadMetrics, loadAuditLogs]);

	useEffect(() => {
		bootstrap();
		return () => {
			if (pollRef.current) {
				clearInterval(pollRef.current);
			}
		};
	}, [bootstrap]);

	useEffect(() => {
		if (task?.id) {
			loadComments(task.id);
		} else {
			setComments([]);
		}
	}, [task?.id]);

	const ensureSession = async () => {
		if (!isBackendOnline) {
			throw new Error('Backend offline');
		}

		const existing = session || (await api.sessions.current());
		if (existing) {
			return existing;
		}
		const newSession = await api.sessions.start({ userName, userRole: role });
		setSession(newSession);
		setSessionId(newSession.id);
		return newSession;
	};

	const handleSelectTemplate = (templateId: string) => {
		setSelectedTemplate(templateId);
		const template = TASK_TEMPLATES.find((item) => item.id === templateId);
		if (template) {
			setCommand(template.command);
			setBusinessSummary(template.context);
			setStatusMessage(`Loaded template: ${template.label}`);
		}
	};

	const handleStartSession = async () => {
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}
		try {
			const newSession = await api.sessions.start({ userName, userRole: role });
			setSession(newSession);
			setSessionId(newSession.id);
			setLoginStatus('pending');
			setStatusMessage('Session restarted with new role.');
			await Promise.all([loadMetrics(), loadAuditLogs()]);
		} catch (err) {
			setError(err instanceof Error ? err.message : 'Failed to start session');
		}
	};

	const handleSubmit = async (event: React.FormEvent) => {
		event.preventDefault();
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}
		if (!command.trim()) {
			setError('Please enter a command to submit.');
			return;
		}

		setError(null);
		setIsSubmitting(true);
		try {
			await ensureSession();
			const createdTask = await api.tasks.submit(command.trim(), {
				dryRun: isDryRun,
				businessSummary,
			});
			setTask(createdTask);
			setComments([]);
			setScreenshots([]);
			setTaskStatus(createdTask.status);
			setStatusMessage(createdTask.requiresApproval ? 'Task requires approval before execution.' : 'Task saved. Review the plan and continue when ready.');
			setCurrentStep(1);
		} catch (err) {
			console.error(err);
			setError(err instanceof Error ? err.message : 'Failed to submit task.');
		} finally {
			setIsSubmitting(false);
		}
	};

	const handleConfirmReview = () => {
		if (!task) return;
		setStatusMessage('Review complete. Confirm console login before running.');
		setCurrentStep(2);
	};

	const handleCheckLogin = async () => {
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}
		try {
			const login = await api.sessions.loginStatus();
			if (login.is_logged_in) {
				setLoginStatus('confirmed');
				setStatusMessage('Login already confirmed. Proceed to run the task.');
				setCurrentStep(3);
			} else {
				setLoginStatus('pending');
				setStatusMessage('Waiting for manual login in the browser session.');
			}
		} catch (err) {
			console.error(err);
			setError('Unable to check login status.');
		}
	};

	const handleConfirmLogin = async () => {
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}
		try {
			await api.sessions.confirmLogin();
			setLoginStatus('confirmed');
			setStatusMessage('Login confirmed. You can now run the task.');
			setCurrentStep(3);
		} catch (err) {
			console.error(err);
			setError('Unable to confirm login. Try again after completing the login flow.');
		}
	};

	const startPolling = (taskId: string) => {
		if (pollRef.current) {
			clearInterval(pollRef.current);
		}

		pollRef.current = setInterval(async () => {
			try {
				const latest = await api.tasks.get(taskId);
				setTask(latest);
				setTaskStatus(latest.status);
				if (latest.actionLog && latest.actionLog.length > 0) {
					const recent = latest.actionLog[latest.actionLog.length - 1];
					const statusLabel = recent.status.replace('_', ' ');
					setStatusMessage(`${recent.title || 'Agent action'} · ${statusLabel}`);
				}

				if (latest.status === 'completed' || latest.status === 'failed') {
					if (pollRef.current) {
						clearInterval(pollRef.current);
					}
					setStatusMessage(latest.status === 'completed' ? 'Task completed successfully.' : (latest.error ?? 'Task failed.'));
					const latestScreenshots = await api.screenshots.getForTask(taskId);
					setScreenshots(latestScreenshots);
					await loadComments(taskId);
					await loadAuditLogs();
					await loadMetrics();
				}
			} catch (err) {
				console.error(err);
				setError('Failed to poll task status.');
			}
		}, 2000);
	};

	const handleRunTask = async () => {
		if (!task) return;
		if (task.isSupported === false) {
			setError(task.unsupportedReason || 'This task is not supported for automation.');
			return;
		}
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}

		setError(null);
		setStatusMessage('Scheduling task execution...');
		setScreenshots([]);
		setTaskStatus('running');

		try {
			await api.tasks.execute(task.id);
			startPolling(task.id);
		} catch (err) {
			console.error(err);
			setTaskStatus(task.status);
			setError('Unable to trigger execution. Please try again.');
		}
	};

	const loadComments = async (taskId: string) => {
		try {
			const data = await api.tasks.getComments(taskId);
			setComments(data);
		} catch (err) {
			console.error('Unable to load comments', err);
		}
	};

	const handleAddComment = async () => {
		if (!task || !newComment.trim()) return;
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}
		try {
			await api.tasks.addComment(task.id, newComment.trim());
			setNewComment('');
			await loadComments(task.id);
			await loadAuditLogs();
		} catch (err) {
			setError(err instanceof Error ? err.message : 'Unable to add comment');
		}
	};

	const handleFetchEvidence = async () => {
		if (!task) return;
		if (!isBackendOnline) {
			setError('Backend offline. Start the server and try again.');
			return;
		}
		try {
			setIsFetchingEvidence(true);
			const evidence = await api.tasks.getEvidence(task.id);
			setTask(evidence.task);
			setScreenshots(evidence.screenshots);
			setComments(evidence.comments);
			setStatusMessage('Evidence bundle refreshed.');
		} catch (err) {
			setError(err instanceof Error ? err.message : 'Failed to fetch evidence');
		} finally {
			setIsFetchingEvidence(false);
		}
	};

	const handleRetryBackend = async () => {
		await bootstrap();
	};

	const renderStepContent = () => {
		const planParams = extractPlanParameters(task?.planContext);
		const recognizedTaskType = getTaskTypeLabel(task?.taskType);
		const isTaskSupported = task?.isSupported ?? true;
		const unsupportedReason = task?.unsupportedReason;

		switch (currentStep) {
			case 0:
				return (
					<form onSubmit={handleSubmit} className="space-y-4">
						<div className="grid gap-4 lg:grid-cols-2">
							<label className="flex flex-col gap-2 text-sm text-text-secondary">
								Display name
								<input
									value={userName}
									onChange={(event) => setUserName(event.target.value)}
									className="rounded-md border border-border bg-surface p-2 text-white focus:outline-none focus:border-primary"
								/>
							</label>
							<label className="flex flex-col gap-2 text-sm text-text-secondary">
								Role
								<select
									value={role}
									onChange={(event) => setRole(event.target.value)}
									className="rounded-md border border-border bg-surface p-2 text-white focus:outline-none focus:border-primary"
								>
									<option value="analyst">Analyst</option>
									<option value="admin">Admin</option>
									<option value="mlops">MLOps</option>
									<option value="devops">DevOps</option>
									<option value="bo">Business Owner</option>
								</select>
							</label>
						</div>
						<div className="flex flex-wrap gap-3">
							<Button variant="ghost" size="sm" onClick={handleStartSession} type="button" disabled={!isBackendOnline}>
								Update active session
							</Button>
						</div>
						<label className="flex flex-col gap-2 text-sm text-text-secondary">
							Task template (optional)
							<select
								value={selectedTemplate}
								onChange={(event) => handleSelectTemplate(event.target.value)}
								className="rounded-md border border-border bg-surface p-2 text-white focus:outline-none focus:border-primary"
							>
								<option value="">Choose a template</option>
								{TASK_TEMPLATES.map((template) => (
									<option key={template.id} value={template.id}>
										{template.label}
									</option>
								))}
							</select>
						</label>
						<p className="text-xs text-text-secondary">
							Supported automations: {SUPPORTED_CAPABILITIES.join(' · ')}
						</p>
						<label className="flex flex-col gap-2 text-sm text-text-secondary">
							Natural-language command
							<textarea
								value={command}
								onChange={(event) => setCommand(event.target.value)}
								className="min-h-[160px] rounded-md border border-border bg-surface p-3 text-white focus:border-primary focus:outline-none"
								placeholder="Example: Enable BigQuery API and grant the viewer role to the analytics team."
							/>
						</label>
						<label className="flex flex-col gap-2 text-sm text-text-secondary">
							Business context / intent
							<textarea
								value={businessSummary}
								onChange={(event) => setBusinessSummary(event.target.value)}
								className="min-h-[80px] rounded-md border border-border bg-surface p-3 text-white focus:border-primary focus:outline-none"
								placeholder="Optional summary that appears in reports"
							/>
						</label>
						<label className="flex items-center gap-2 text-sm text-text-secondary">
							<input
								type="checkbox"
								checked={isDryRun}
								onChange={(event) => setIsDryRun(event.target.checked)}
								className="h-4 w-4"
							/>
							Run as dry-run preview
						</label>
						<Button type="submit" variant="primary" disabled={isSubmitting || !isBackendOnline}>
							{isSubmitting ? 'Saving...' : 'Generate plan'}
						</Button>
					</form>
				);
			case 1:
				return (
					<div className="space-y-4">
						<div className="flex flex-wrap items-center gap-3 text-sm">
							<Badge variant="info">Dry run: {task?.isDryRun ? 'Yes' : 'No'}</Badge>
							<Badge variant={task?.requiresApproval ? 'warning' : 'success'}>
								{task?.requiresApproval ? 'Approval required' : 'No approval needed'}
							</Badge>
							<Badge variant={riskBadge.variant}>
								Risk: {planRiskLevel ? capitalize(planRiskLevel) : riskBadge.label}
							</Badge>
						</div>
						{(recognizedTaskType || planParams.project_id || planParams.zone || planParams.region) && (
							<div className="flex flex-wrap gap-2 text-xs text-text-secondary">
								{recognizedTaskType && <Badge variant="info">Capability: {recognizedTaskType}</Badge>}
								{planParams.project_id && (
									<Badge variant="success">
										Project: {planParams.project_id}
									</Badge>
								)}
								{planParams.zone && <Badge variant="secondary">Zone: {planParams.zone}</Badge>}
								{planParams.region && <Badge variant="secondary">Region: {planParams.region}</Badge>}
							</div>
						)}
						{task?.planSteps && task.planSteps.length > 0 && (
							<div className="space-y-3 rounded-md border border-border bg-surface/70 p-4">
								<p className="text-sm text-text-secondary">Plan preview</p>
								<ol className="list-decimal space-y-2 pl-5 text-white text-sm">
									{task.planSteps.map((step) => (
										<li key={step}>{step}</li>
									))}
								</ol>
							</div>
						)}
						{!isTaskSupported && (
							<div className="rounded-md border border-warning/40 bg-warning/10 p-3 text-sm text-warning">
								This command is not automated yet.
								<div className="mt-2 text-xs text-warning/80">
									Supported now: {SUPPORTED_CAPABILITIES.join(' · ')}
								</div>
							</div>
						)}
						{task?.requiresApproval && (
							<div className="rounded-md border border-warning/30 bg-warning/10 p-3 text-sm text-warning flex items-center justify-between gap-3">
								<span>Approval required before execution.</span>
								{session?.role === 'admin' && (
									<Button
										variant="secondary"
										onClick={async () => {
											try {
												setIsApproving(true);
												await api.tasks.approve(task.id);
												const refreshed = await api.tasks.get(task.id);
												setTask(refreshed);
												setStatusMessage('Task approved.');
												await loadAuditLogs();
											} catch (err) {
												setError(err instanceof Error ? err.message : 'Failed to approve task');
											} finally {
												setIsApproving(false);
											}
										}}
										disabled={isApproving || task.approved}
									>
										{task.approved ? 'Approved' : 'Approve'}
									</Button>
								)}
							</div>
						)}
						<div className="flex flex-wrap gap-3">
							<Button variant="primary" onClick={handleConfirmReview} disabled={!isBackendOnline || !task}>
								Looks good
							</Button>
							<Button variant="ghost" onClick={() => setCurrentStep(0)}>Edit command</Button>
						</div>
					</div>
				);
			case 2:
				return (
					<div className="space-y-4">
						<p className="text-text-secondary">
							Log into the Google Cloud Console inside the managed browser. Once the console reflects your target project, confirm below.
						</p>
						<p className="text-xs text-text-secondary">
							{IS_MOCK_MODE
								? 'Mock mode does not touch live cloud resources. The workflow still walks through login to simulate production guardrails.'
								: 'Live mode uses GOOGLE_APPLICATION_CREDENTIALS for API calls and your console login for screenshots. Confirm the console is authenticated before running.'}
						</p>
						<div className="flex flex-wrap gap-3">
							<Button onClick={handleCheckLogin} disabled={!isBackendOnline}>Check login status</Button>
							<Button variant="primary" onClick={handleConfirmLogin} disabled={!isBackendOnline}>I've logged in</Button>
						</div>
						<p className="text-sm text-text-secondary">
							Current login state:{' '}
							<span className="text-white capitalize">{loginStatus}</span>
						</p>
					</div>
				);
			case 3:
				const runDisabled =
					!task ||
					!isBackendOnline ||
					loginStatus !== 'confirmed' ||
					taskStatus === 'running' ||
					(task.requiresApproval && !task.approved) ||
					!isTaskSupported;
				return (
					<div className="space-y-4">
						<p className="text-text-secondary">Run the task, then monitor progress, action log, evidence, and comments.</p>
						<Button
							variant="primary"
							onClick={handleRunTask}
							disabled={runDisabled}
						>
							{taskStatus === 'running' ? 'Running...' : 'Run task'}
						</Button>
						{!isTaskSupported && (
							<div className="rounded-md border border-warning/40 bg-warning/10 p-3 text-sm text-warning">
								This task is not supported for automation yet. {unsupportedReason || 'Try one of the supported audit playbooks (projects, service accounts, BigQuery API, IAM policies).'}
							</div>
						)}
						{taskStatus === 'running' && (
							<div className="flex items-center gap-2 text-sm text-text-secondary">
								<Spinner size="sm" />
								<span>Executing task via automation agent...</span>
							</div>
						)}
						{task?.actionLog && task.actionLog.length > 0 && (
							<div className="rounded-md border border-border bg-surface/60 p-3 space-y-3">
								<p className="text-sm text-text-secondary">Action timeline</p>
								<ActionTimeline actions={task.actionLog} />
							</div>
						)}
						{task?.result?.payload && (
							<CapabilityResultCard payload={task.result.payload} headline="Structured result" />
						)}
						{task?.planSteps && (
							<div className="rounded-md border border-border bg-surface/60 p-3">
								<p className="text-sm text-text-secondary mb-2">Plan overview</p>
								<ol className="list-decimal pl-5 text-sm text-white space-y-1">
									{task.planSteps.map((step) => (
										<li key={step}>{step}</li>
									))}
								</ol>
							</div>
						)}
						{task?.businessSummary && (
							<p className="text-sm text-text-secondary">
								<strong className="text-white">Business summary:</strong> {task.businessSummary}
							</p>
						)}
						<div className="flex flex-wrap gap-3">
							<Button variant="secondary" onClick={handleFetchEvidence} disabled={isFetchingEvidence || !task || !isBackendOnline}>
								{isFetchingEvidence ? 'Fetching evidence...' : 'Refresh Evidence Bundle'}
							</Button>
						</div>
						<div className="space-y-2">
							<div className="flex items-center justify-between">
								<p className="text-sm text-text-secondary">Team comments</p>
								<Button variant="ghost" onClick={handleAddComment} disabled={!newComment.trim() || !task || !isBackendOnline}>
									Add comment
								</Button>
							</div>
							<textarea
								value={newComment}
								onChange={(event) => setNewComment(event.target.value)}
								className="w-full rounded-md border border-border bg-surface p-2 text-white focus:border-primary focus:outline-none"
								placeholder="Share run notes or approvals..."
							/>
							<div className="space-y-2 max-h-40 overflow-auto border border-border rounded-md p-3">
								{comments.length === 0 && <p className="text-xs text-text-secondary">No comments yet.</p>}
								{comments.map((comment) => (
									<div key={comment.id} className="text-sm text-text-secondary border-b border-border/40 pb-2 last:border-b-0 last:pb-0">
										<p className="text-white font-semibold">{comment.authorRole}</p>
										<p>{comment.message}</p>
									</div>
								))}
							</div>
						</div>
					</div>
				);
			default:
				return null;
		}
	};

	const planRiskLevel = getPlanRiskFromContext(task?.planContext as Record<string, unknown> | null);
	const riskBadge = planRiskLevel ? mapPlanRiskBadge(planRiskLevel) : getRiskLevelBadge(task?.command ?? command);

	return (
		<div className="min-h-screen bg-background text-white">
			<ProductHeader
				modeLabel={MODE_LABEL}
				modeDescription={MODE_DESCRIPTION}
				action={{ label: 'View history', href: '/history', variant: 'secondary' }}
			/>
			<div className="mx-auto max-w-7xl px-6 py-8 space-y-6">
				<div className="grid gap-6 lg:grid-cols-[220px_minmax(0,1fr)_320px]">
					<div className="hidden lg:block">
						<StepSidebar
							currentStep={currentStep}
							taskStatus={taskStatus}
							loginStatus={loginStatus}
						/>
					</div>
					<div className="space-y-6">
						{hasCheckedHealth && !isBackendOnline && (
							<div className="rounded-md border border-warning/40 bg-warning/10 px-4 py-3 text-sm text-warning flex flex-wrap items-center justify-between gap-3">
								<span>Unable to reach the backend. Start the Django server and retry.</span>
								<Button variant="secondary" onClick={handleRetryBackend}>
									Retry connection
								</Button>
							</div>
						)}

						{error && (
							<div className="rounded-md border border-error/40 bg-error/10 px-4 py-3 text-sm text-error">
								{error}
							</div>
						)}

						<Card>
							<CardHeader>
								<CardTitle>Operational Metrics</CardTitle>
							</CardHeader>
							<CardContent className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
								<MetricStat label="Total tasks" value={metrics?.total_tasks} />
								<MetricStat label="Running" value={metrics?.running_tasks} />
								<MetricStat label="Pending approval" value={metrics?.pending_tasks} />
								<MetricStat label="Completed" value={metrics?.completed_tasks} />
							</CardContent>
						</Card>

						<Card>
							<CardHeader className="flex items-center justify-between gap-2">
								<div>
									<CardTitle>{WIZARD_STEPS[currentStep]} Step</CardTitle>
									<p className="text-sm text-text-secondary">{STEP_METADATA[currentStep]?.description}</p>
								</div>
								<Badge variant={riskBadge.variant}>Risk: {riskBadge.label}</Badge>
							</CardHeader>
							<CardContent>{renderStepContent()}</CardContent>
							{statusMessage && (
								<CardFooter>
									<p className="text-sm text-text-secondary">{statusMessage}</p>
								</CardFooter>
							)}
						</Card>
					</div>

					<div className="space-y-6 lg:sticky lg:top-24 h-fit">
						{session && (
							<Card>
								<CardHeader>
									<CardTitle>Session Status</CardTitle>
								</CardHeader>
								<CardContent className="grid gap-3 text-sm text-text-secondary">
									<DetailRow label="Session ID" value={session.id} mono />
									<DetailRow label="Connected" value={session.isConnected ? 'Yes' : 'No'} />
									<DetailRow label="Logged in" value={session.isLoggedIn ? 'Yes' : 'No'} />
									<DetailRow label="Mode" value={IS_MOCK_MODE ? 'Mock sandbox' : 'Live agent'} />
									<DetailRow label="Last activity" value={session.lastActivityAt ? formatTimestamp(session.lastActivityAt) : '—'} />
									<DetailRow label="Role" value={session.role} />
									<DetailRow label="User" value={session.userName} />
								</CardContent>
							</Card>
						)}

						{task && (
							<Card>
								<CardHeader>
									<CardTitle>Current Task</CardTitle>
								</CardHeader>
								<CardContent className="space-y-3 text-sm text-text-secondary">
									<p><strong className="text-white">Command:</strong> {task.command}</p>
									<p><strong className="text-white">Status:</strong> <span className="capitalize">{taskStatus ?? task.status}</span></p>
									<p><strong className="text-white">Dry run:</strong> {task.isDryRun ? 'Yes' : 'No'}</p>
									<p><strong className="text-white">Approval:</strong> {task.requiresApproval ? (task.approved ? 'Approved' : 'Pending') : 'Not required'}</p>
									{task.result?.message && (
										<p><strong className="text-white">Result:</strong> {task.result.message}</p>
									)}
									{task.metrics && (
										<div className="rounded border border-border/60 px-3 py-2 text-xs">
											<p className="text-text-secondary">Metrics</p>
											<p>Actions: {task.metrics.actionsCompleted ?? 0}/{task.metrics.actionsTotal ?? task.steps}</p>
											<p>Screenshots: {task.metrics.screenshotsCaptured ?? screenshots.length}</p>
											{typeof task.metrics.resourcesDiscovered === 'number' && (
												<p>Resources: {task.metrics.resourcesDiscovered}</p>
											)}
											{typeof task.metrics.durationSeconds === 'number' && (
												<p>Duration: {Math.max(1, Math.round(task.metrics.durationSeconds))}s</p>
											)}
										</div>
									)}
									{task.error && <p className="text-error">{task.error}</p>}
								</CardContent>
							</Card>
						)}

						{screenshots.length > 0 && (
							<Card>
								<CardHeader>
									<CardTitle>Screenshots</CardTitle>
								</CardHeader>
								<CardContent>
									<div className="grid gap-4">
										{screenshots.map((shot) => (
											<figure key={shot.id} className="space-y-2 rounded border border-border p-2">
												<img
													src={shot.url}
													alt={shot.caption || `Screenshot ${shot.id}`}
													className="w-full rounded"
												/>
												<figcaption className="text-xs text-text-secondary flex flex-col gap-1">
													<div className="font-medium text-white">{shot.caption || 'Captured step'}</div>
													<div>{formatTimestamp(shot.timestamp)}</div>
												</figcaption>
											</figure>
										))}
									</div>
								</CardContent>
							</Card>
						)}

						{auditLogs.length > 0 && (
							<Card>
								<CardHeader>
									<CardTitle>Recent Audit Logs</CardTitle>
								</CardHeader>
								<CardContent className="space-y-3 max-h-80 overflow-y-auto">
									{auditLogs.map((log) => (
										<div key={log.id} className="border-b border-border/40 pb-2 last:border-b-0 last:pb-0">
											<p className="text-white font-semibold">{log.event_type}</p>
											<p className="text-sm text-text-secondary">{log.message}</p>
											<p className="text-xs text-text-secondary">{log.actor_role} · {formatTimestamp(log.created_at)}</p>
										</div>
									))}
								</CardContent>
							</Card>
						)}
					</div>
				</div>
			</div>
		</div>
	);
}

type AuditLog = {
	id: string;
	event_type: string;
	actor_role: string;
	message: string;
	created_at: string;
};

interface MetricStatProps {
	label: string;
	value?: number;
}

function MetricStat({ label, value }: MetricStatProps) {
	return (
		<div className="rounded-lg border border-border/70 bg-surface/60 p-3">
			<p className="text-sm text-text-secondary">{label}</p>
			<p className="text-2xl font-semibold text-white">{typeof value === 'number' ? value : '—'}</p>
		</div>
	);
}

interface DetailRowProps {
	label: string;
	value: string;
	mono?: boolean;
}

function DetailRow({ label, value, mono }: DetailRowProps) {
	return (
		<div>
			<span className="text-text-secondary">{label}</span>
			<p className={cn('text-white', mono && 'font-mono break-all text-xs')}>{value}</p>
		</div>
	);
}

interface StepSidebarProps {
	currentStep: number;
	taskStatus: TaskStatus | null;
	loginStatus: 'unknown' | 'pending' | 'confirmed';
}

function StepSidebar({ currentStep, taskStatus, loginStatus }: StepSidebarProps) {
	return (
		<div className="rounded-2xl border border-border/60 bg-surface/60 p-4 space-y-4">
			<p className="text-sm font-semibold uppercase tracking-wide text-text-secondary">Workflow</p>
			<div className="space-y-4">
				{STEP_METADATA.map((step, index) => {
					const isActive = index === currentStep;
					const isComplete = index < currentStep || (index === 3 && taskStatus === 'completed');
					const statusLabel = getStepStatusLabel(index, currentStep, taskStatus, loginStatus);
					return (
						<div key={step.title} className={cn(
							'flex gap-3 rounded-xl border px-3 py-3',
							isActive ? 'border-primary/80 bg-primary/10' : 'border-border/60'
						)}>
							<div
								className={cn(
									'flex h-10 w-10 items-center justify-center rounded-full text-lg',
									isComplete ? 'bg-primary text-white' : isActive ? 'border border-primary text-primary' : 'border border-border text-text-secondary'
								)}
							>
								{step.icon}
							</div>
							<div className="flex-1">
								<div className="flex items-center justify-between">
									<p className="font-semibold text-white">{step.title}</p>
									<span className="text-xs text-text-secondary capitalize">{statusLabel}</span>
								</div>
								<p className="text-xs text-text-secondary">{step.description}</p>
							</div>
						</div>
					);
				})}
			</div>
		</div>
	);
}

interface ActionTimelineProps {
	actions: TaskAction[];
}

function ActionTimeline({ actions }: ActionTimelineProps) {
	if (!actions || actions.length === 0) {
		return <p className="text-xs text-text-secondary">No actions recorded yet.</p>;
	}

	const statusStyles: Record<string, string> = {
		completed: 'bg-green-400/10 text-green-300',
		in_progress: 'bg-yellow-400/10 text-yellow-300',
		failed: 'bg-error/10 text-error',
		pending: 'bg-border/30 text-text-secondary',
	};

	return (
		<div className="space-y-3">
			{actions.map((action) => (
				<div key={action.step} className="rounded-md border border-border/60 p-3">
					<div className="flex flex-wrap items-center justify-between gap-3">
						<div>
							<p className="text-white font-semibold">
								Step {action.step}: {action.title || 'Agent action'}
							</p>
							{action.description && <p className="text-sm text-text-secondary">{action.description}</p>}
						</div>
						<span
							className={cn(
								'rounded-full px-3 py-1 text-xs font-semibold capitalize',
								statusStyles[action.status] || 'bg-border/30 text-text-secondary'
							)}
						>
							{action.status.replace('_', ' ')}
						</span>
					</div>
					<div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-text-secondary">
						{action.startedAt && <span>Started {formatTimestamp(action.startedAt)}</span>}
						{action.completedAt && <span>Ended {formatTimestamp(action.completedAt)}</span>}
						{action.evidence?.url && (
							<a
								href={action.evidence.url}
								target="_blank"
								rel="noreferrer"
								className="text-primary hover:underline"
							>
								View evidence
							</a>
						)}
						{action.metadata &&
							Object.entries(action.metadata).map(([key, value]) => (
								<span key={key} className="rounded bg-border/30 px-2 py-1 text-[11px] capitalize">
									{key}: {value}
								</span>
							))}
					</div>
				</div>
			))}
		</div>
	);
}

function capitalize(value: string) {
	if (!value) return value;
	return value.charAt(0).toUpperCase() + value.slice(1);
}

function getStepStatusLabel(
	index: number,
	currentStep: number,
	taskStatus: TaskStatus | null,
	loginStatus: 'unknown' | 'pending' | 'confirmed',
) {
	if (index < currentStep || (index === 3 && taskStatus === 'completed')) {
		return 'done';
	}
	if (index === 2) {
		return loginStatus;
	}
	if (index === 3 && taskStatus) {
		return taskStatus;
	}
	return index === currentStep ? 'active' : 'pending';
}

function getRiskLevelBadge(command: string) {
	const normalized = command.toLowerCase();
	const isHigh = SENSITIVE_KEYWORDS.some((keyword) => normalized.includes(keyword));
	if (isHigh) {
		return { label: 'High', variant: 'error' as const };
	}
	if (normalized.includes('update') || normalized.includes('modify')) {
		return { label: 'Medium', variant: 'warning' as const };
	}
	return { label: 'Low', variant: 'success' as const };
}

const TASK_TYPE_LABELS: Record<string, string> = {
	list_vms: 'List VM instances',
	list_projects: 'List projects',
	list_service_accounts: 'List service accounts',
	check_bigquery_api: 'Check BigQuery API',
	show_iam_policies: 'Show IAM policies',
};

function getTaskTypeLabel(taskType?: string | null): string | null {
	if (!taskType) return null;
	return TASK_TYPE_LABELS[taskType] || taskType.replace(/_/g, ' ');
}

function extractPlanParameters(planContext?: Record<string, unknown> | null): Record<string, string> {
	if (!planContext || typeof planContext !== 'object') {
		return {};
	}
	const params = (planContext as Record<string, unknown>)['parameters'];
	if (params && typeof params === 'object') {
		return params as Record<string, string>;
	}
	return {};
}

type RiskLevel = 'low' | 'medium' | 'high';

function getPlanRiskFromContext(planContext?: Record<string, unknown> | null): RiskLevel | undefined {
	if (planContext && typeof planContext === 'object') {
		const risk = (planContext as Record<string, unknown>).risk_level;
		if (risk === 'low' || risk === 'medium' || risk === 'high') {
			return risk;
		}
	}
	return undefined;
}

function mapPlanRiskBadge(risk: RiskLevel) {
	switch (risk) {
		case 'high':
			return { label: 'High', variant: 'error' as const };
		case 'medium':
			return { label: 'Medium', variant: 'warning' as const };
		default:
			return { label: 'Low', variant: 'success' as const };
	}
}
