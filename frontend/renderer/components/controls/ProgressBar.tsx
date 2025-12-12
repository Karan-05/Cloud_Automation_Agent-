'use client';

import React from 'react';
import { cn } from '@/lib/utils';

interface ProgressBarProps {
	progress: number; // 0-100
	variant?: 'primary' | 'success' | 'warning' | 'error';
	showLabel?: boolean;
}

export function ProgressBar({
	progress,
	variant = 'primary',
	showLabel = false,
}: ProgressBarProps) {
	const variantColors = {
		primary: 'bg-primary',
		success: 'bg-success',
		warning: 'bg-warning',
		error: 'bg-error',
	};

	const clampedProgress = Math.min(Math.max(progress, 0), 100);

	return (
		<div className="w-full">
			{showLabel && (
				<div className="flex justify-between mb-1">
					<span className="text-sm text-text-secondary">Progress</span>
					<span className="text-sm text-text-primary">{clampedProgress}%</span>
				</div>
			)}
			<div className="w-full h-2 bg-surface rounded-full overflow-hidden">
				<div
					className={cn(
						'h-full transition-all duration-300',
						variantColors[variant]
					)}
					style={{ width: `${clampedProgress}%` }}
				/>
			</div>
		</div>
	);
}
