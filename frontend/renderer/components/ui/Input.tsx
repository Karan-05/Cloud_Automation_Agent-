import React from 'react';
import { cn } from '@/lib/utils';

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
	error?: boolean;
	helperText?: string;
}

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
	({ className, error, helperText, ...props }, ref) => {
		return (
			<div className="w-full">
				<input
					ref={ref}
					className={cn(
						'w-full px-3 py-2 bg-surface border rounded text-text-primary placeholder:text-text-secondary',
						'focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent',
						'disabled:opacity-50 disabled:cursor-not-allowed',
						error ? 'border-error focus:ring-error' : 'border-border',
						className
					)}
					{...props}
				/>
				{helperText && (
					<p className={cn(
						'mt-1 text-sm',
						error ? 'text-error' : 'text-text-secondary'
					)}>
						{helperText}
					</p>
				)}
			</div>
		);
	}
);

Input.displayName = 'Input';
