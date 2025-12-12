'use client';

import React, { useState } from 'react';
import { TAB_BAR_HEIGHT_PX } from '@/lib/constants';
import { TabItem } from './TabItem';

export function TabBar() {
	// In a real implementation, this would come from the backend via WebSocket
	// For now, we'll use placeholder data
	const [tabs] = useState([
		{ id: '1', title: 'Google Cloud Console', favicon: null, active: true },
	]);

	return (
		<div
			className="bg-surface border-b border-border flex items-center gap-1 px-2"
			style={{ height: `${TAB_BAR_HEIGHT_PX}px` }}
		>
			{tabs.map((tab) => (
				<TabItem
					key={tab.id}
					title={tab.title}
					favicon={tab.favicon}
					active={tab.active}
				/>
			))}
		</div>
	);
}
