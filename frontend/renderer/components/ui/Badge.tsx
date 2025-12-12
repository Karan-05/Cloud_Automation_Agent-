import React from 'react';
import { cn } from '@/lib/utils';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
	variant?: 'default' | 'success' | 'warning' | 'error' | 'info';
	children: React.ReactNode;
}

export function Badge({ variant = 'default', className, children, ...props }: BadgeProps) {
	const variantStyles = {
		default: 'bg-surface text-text-primary border-border',
		success: 'bg-success/20 text-success border-success',
		warning: 'bg-warning/20 text-warning border-warning',
		error: 'bg-error/20 text-error border-error',
		info: 'bg-primary/20 text-primary border-primary',
	};

	return (
		<span
			className={cn(
				'inline-flex items-center px-2 py-1 text-xs font-medium rounded border',
				variantStyles[variant],
				className
			)}
			{...props}
		>
			{children}
		</span>
	);
}
