'use client';

import React from 'react';
import { useBrowserView } from '@/hooks/useBrowserView';
import { TabBar } from './TabBar';
import { LoadingState } from './LoadingState';

export function BrowserContainer() {
	const { containerRef, handleClick } = useBrowserView();

	return (
		<div className="flex flex-col h-full bg-background">
			<TabBar />
			<div
				ref={containerRef}
				className="flex-1 relative bg-background"
				onClick={handleClick}
			>
				{/* BrowserView will be positioned here by Electron */}
				<LoadingState />
			</div>
		</div>
	);
}
