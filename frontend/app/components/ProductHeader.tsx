'use client';

import React from 'react';
import Link from 'next/link';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';

interface ProductHeaderProps {
	modeLabel: string;
	modeDescription?: string;
	action?: {
		label: string;
		href: string;
		variant?: 'primary' | 'secondary' | 'ghost';
	};
	secondaryAction?: React.ReactNode;
}

export function ProductHeader({
	modeLabel,
	modeDescription,
	action,
	secondaryAction,
}: ProductHeaderProps) {
	return (
		<header className="border-b border-border/60 bg-surface/60 backdrop-blur-md">
			<div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
				<div>
					<p className="text-lg font-semibold text-white">Cloud Console Automation Agent</p>
					<p className="text-sm text-text-secondary">
						Submit cloud change requests, review guardrails, and watch the agent execute with evidence.
					</p>
				</div>
				<div className="flex flex-wrap items-center gap-3">
					<Badge variant="info">
						{modeLabel}
					</Badge>
					{modeDescription && (
						<span className="text-xs text-text-secondary">{modeDescription}</span>
					)}
					{secondaryAction}
					{action && (
						<Link href={action.href}>
							<Button variant={action.variant ?? 'primary'} size="sm">
								{action.label}
							</Button>
						</Link>
					)}
				</div>
			</div>
		</header>
	);
}
