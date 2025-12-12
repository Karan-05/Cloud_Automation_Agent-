'use client';

import React from 'react';
import type { CapabilityResultPayload } from '@/types/task';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { cn, formatTimestamp } from '@/lib/utils';

interface CapabilityResultCardProps {
	payload?: CapabilityResultPayload;
	headline?: string;
	compact?: boolean;
}

export function CapabilityResultCard({ payload, headline, compact = false }: CapabilityResultCardProps) {
	if (!payload) {
		return null;
	}

	const columns = payload.columns ?? [];
	const resources = payload.resources ?? [];
	const metrics = Object.entries(payload.metrics ?? {}).filter(([, value]) => value !== undefined && value !== null);
	const parameters = payload.parameters ?? {};

	return (
		<Card className={cn('border border-border/60 bg-surface/50', compact && 'bg-surface/30')}>
			<CardHeader className="flex flex-wrap items-center justify-between gap-3">
				<div>
					<CardTitle>{headline || 'Result summary'}</CardTitle>
					<p className="text-xs text-text-secondary capitalize">{payload.capability.replace(/_/g, ' ')}</p>
				</div>
				<div className="flex flex-wrap gap-2 text-xs">
					{typeof parameters.project_id === 'string' && (
						<Badge variant="secondary">Project: {parameters.project_id}</Badge>
					)}
					{typeof parameters.zone === 'string' && (
						<Badge variant="secondary">Zone: {parameters.zone}</Badge>
					)}
					{typeof parameters.region === 'string' && (
						<Badge variant="secondary">Region: {parameters.region}</Badge>
					)}
				</div>
			</CardHeader>
			<CardContent className="space-y-4 text-sm text-text-secondary">
				{metrics.length > 0 && (
					<div className="flex flex-wrap gap-2 text-xs">
						{metrics.map(([key, value]) => (
							<Badge key={key} variant="ghost" className="bg-border/40 text-white">
								{formatLabel(key)}: {formatMetricValue(value)}
							</Badge>
						))}
					</div>
				)}
				{columns.length > 0 && resources.length > 0 ? (
					<div className="overflow-auto rounded-md border border-border/50">
						<table className="min-w-full text-sm">
							<thead className="bg-surface/40 text-xs uppercase text-text-secondary">
								<tr>
									{columns.map((column) => (
										<th key={column.key} className="px-3 py-2 text-left font-semibold">
											{column.label}
										</th>
									))}
								</tr>
							</thead>
							<tbody>
								{resources.map((resource, index) => (
									<tr key={`${resource.name ?? index}-${index}`} className="border-t border-border/40 text-white">
										{columns.map((column) => (
											<td key={column.key} className="px-3 py-2">
												{formatCellValue(resource[column.key])}
											</td>
										))}
									</tr>
								))}
							</tbody>
						</table>
					</div>
				) : (
					<div className="rounded border border-border/60 bg-surface/30 px-3 py-2 text-xs">
						No structured resources returned for this run.
					</div>
				)}
				{payload.generated_at && (
					<p className="text-xs text-text-secondary">
						Generated {formatTimestamp(payload.generated_at)}
					</p>
				)}
				{payload.notes && (
					<p className="text-xs text-text-secondary">Notes: {payload.notes}</p>
				)}
			</CardContent>
		</Card>
	);
}

function formatLabel(key: string) {
	return key.replace(/_/g, ' ');
}

function formatMetricValue(value: string | number | boolean) {
	if (typeof value === 'boolean') {
		return value ? 'Yes' : 'No';
	}
	return value;
}

function formatCellValue(value: unknown) {
	if (value === null || value === undefined || value === '') {
		return '—';
	}
	if (typeof value === 'boolean') {
		return value ? 'Enabled' : 'Disabled';
	}
	if (typeof value === 'object') {
		return JSON.stringify(value);
	}
	return String(value);
}
