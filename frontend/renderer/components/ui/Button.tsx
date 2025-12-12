import React from 'react';
import { cn } from '@/lib/utils';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
	variant?: 'primary' | 'secondary' | 'success' | 'warning' | 'error' | 'ghost';
	size?: 'sm' | 'md' | 'lg';
	children: React.ReactNode;
}

export function Button({
	variant = 'primary',
	size = 'md',
	className,
	children,
	disabled,
	...props
}: ButtonProps) {
	const baseStyles = 'inline-flex items-center justify-center font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed';

	const variantStyles = {
		primary: 'bg-primary text-white hover:bg-primary/90 focus:ring-primary',
		secondary: 'bg-surface text-text-primary hover:bg-surface/80 border border-border focus:ring-primary',
		success: 'bg-success text-white hover:bg-success/90 focus:ring-success',
		warning: 'bg-warning text-white hover:bg-warning/90 focus:ring-warning',
		error: 'bg-error text-white hover:bg-error/90 focus:ring-error',
		ghost: 'bg-transparent text-text-primary hover:bg-surface focus:ring-primary',
	};

	const sizeStyles = {
		sm: 'px-3 py-1.5 text-sm rounded',
		md: 'px-4 py-2 text-base rounded',
		lg: 'px-6 py-3 text-lg rounded-lg',
	};

	return (
		<button
			className={cn(
				baseStyles,
				variantStyles[variant],
				sizeStyles[size],
				className
			)}
			disabled={disabled}
			{...props}
		>
			{children}
		</button>
	);
}
