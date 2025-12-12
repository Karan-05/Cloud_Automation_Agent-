import React from 'react';
import { cn } from '@/lib/utils';

export interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
	children: React.ReactNode;
}

export function Card({ className, children, ...props }: CardProps) {
	return (
		<div
			className={cn(
				'bg-surface border border-border rounded-lg p-4',
				className
			)}
			{...props}
		>
			{children}
		</div>
	);
}

export function CardHeader({ className, children, ...props }: CardProps) {
	return (
		<div
			className={cn('mb-4', className)}
			{...props}
		>
			{children}
		</div>
	);
}

export function CardTitle({ className, children, ...props }: CardProps) {
	return (
		<h3
			className={cn('text-lg font-semibold text-text-primary', className)}
			{...props}
		>
			{children}
		</h3>
	);
}

export function CardContent({ className, children, ...props }: CardProps) {
	return (
		<div className={cn('', className)} {...props}>
			{children}
		</div>
	);
}

export function CardFooter({ className, children, ...props }: CardProps) {
	return (
		<div
			className={cn('mt-4 pt-4 border-t border-border', className)}
			{...props}
		>
			{children}
		</div>
	);
}
