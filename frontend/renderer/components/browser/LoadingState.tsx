'use client';

import React from 'react';
import { Spinner } from '@/components/ui/Spinner';

export function LoadingState() {
	return (
		<div className="absolute inset-0 flex flex-col items-center justify-center bg-background text-text-secondary">
			<Spinner size="lg" />
			<p className="mt-4 text-sm">Loading browser...</p>
		</div>
	);
}
