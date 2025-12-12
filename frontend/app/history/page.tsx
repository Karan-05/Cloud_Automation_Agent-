'use client';

import React from 'react';
import { ProductHeader } from '../components/ProductHeader';
import { HistoryPanel } from '@/components/history/HistoryPanel';

const AGENT_MODE = (process.env.NEXT_PUBLIC_AGENT_MODE || 'mock').toLowerCase();
const MODE_LABEL = AGENT_MODE === 'mock' ? 'Mock Mode' : AGENT_MODE === 'live' ? 'Live Agent' : AGENT_MODE;
const MODE_DESCRIPTION = AGENT_MODE === 'mock'
	? 'Sandboxed agent emitting realistic evidence for demos.'
	: 'Connected to a real browser session.';

export default function HistoryPage() {
	return (
		<div className="min-h-screen bg-background text-white">
			<ProductHeader
				modeLabel={MODE_LABEL}
				modeDescription={MODE_DESCRIPTION}
				action={{ label: 'Back to wizard', href: '/', variant: 'primary' }}
			/>
			<div className="mx-auto max-w-7xl px-6 py-8">
				<div className="rounded-2xl border border-border/60 bg-surface/40 p-4 lg:p-6">
					<HistoryPanel />
				</div>
			</div>
		</div>
	);
}
