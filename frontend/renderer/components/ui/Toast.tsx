import React, { useEffect, useState } from 'react';
import { cn } from '@/lib/utils';

export interface ToastProps {
	message: string;
	type?: 'success' | 'error' | 'info' | 'warning';
	duration?: number;
	onClose?: () => void;
}

export function Toast({ message, type = 'info', duration = 3000, onClose }: ToastProps) {
	const [isVisible, setIsVisible] = useState(true);

	useEffect(() => {
		const timer = setTimeout(() => {
			setIsVisible(false);
			if (onClose) {
				setTimeout(onClose, 300); // Wait for fade out animation
			}
		}, duration);

		return () => clearTimeout(timer);
	}, [duration, onClose]);

	const typeStyles = {
		success: 'bg-success/90 text-white',
		error: 'bg-error/90 text-white',
		warning: 'bg-warning/90 text-white',
		info: 'bg-primary/90 text-white',
	};

	const typeIcons = {
		success: '✓',
		error: '✕',
		warning: '⚠',
		info: 'ℹ',
	};

	return (
		<div
			className={cn(
				'fixed bottom-4 right-4 z-50 flex items-center gap-2 px-4 py-3 rounded-lg shadow-lg transition-opacity duration-300',
				typeStyles[type],
				isVisible ? 'opacity-100' : 'opacity-0'
			)}
		>
			<span className="text-lg">{typeIcons[type]}</span>
			<span className="text-sm font-medium">{message}</span>
			{onClose && (
				<button
					onClick={() => {
						setIsVisible(false);
						setTimeout(onClose, 300);
					}}
					className="ml-2 text-white hover:text-gray-200"
				>
					✕
				</button>
			)}
		</div>
	);
}
