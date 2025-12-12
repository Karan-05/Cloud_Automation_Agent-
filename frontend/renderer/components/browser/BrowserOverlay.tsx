'use client';

import React from 'react';

interface BrowserOverlayProps {
	onClick?: (event: React.MouseEvent<HTMLDivElement>) => void;
}

export function BrowserOverlay({ onClick }: BrowserOverlayProps) {
	return (
		<div
			className="absolute inset-0 z-10 cursor-pointer"
			onClick={onClick}
			style={{ pointerEvents: 'auto' }}
		>
			{/* Transparent overlay for click capture */}
		</div>
	);
}
