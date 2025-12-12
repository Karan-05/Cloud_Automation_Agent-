'use client';

import React from 'react';
import { useAgentStatus } from '@/hooks/useAgentStatus';
import { formatAgentStatus } from '@/lib/formatters';

export function Header() {
	const { status } = useAgentStatus();

	return (
		<header className="h-14 bg-surface border-b border-border flex items-center justify-between px-6">
			<div className="flex items-center gap-3">
				<h1 className="text-lg font-semibold text-text-primary">
					Cloud Console Manager
				</h1>
			</div>
			<div className="flex items-center gap-4">
				<div className="text-sm text-text-secondary">
					Status: <span className="text-text-primary">{formatAgentStatus(status)}</span>
				</div>
			</div>
		</header>
	);
}
