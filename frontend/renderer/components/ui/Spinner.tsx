import React from 'react';
import { cn } from '@/lib/utils';

export interface SpinnerProps {
	size?: 'sm' | 'md' | 'lg';
	className?: string;
}

export function Spinner({ size = 'md', className }: SpinnerProps) {
	const sizeStyles = {
		sm: 'h-4 w-4 border-2',
		md: 'h-6 w-6 border-2',
		lg: 'h-8 w-8 border-3',
	};

	return (
		<div
			className={cn(
				'inline-block animate-spin rounded-full border-solid border-primary border-r-transparent',
				sizeStyles[size],
				className
			)}
			role="status"
			aria-label="Loading"
		>
			<span className="sr-only">Loading...</span>
		</div>
	);
}
