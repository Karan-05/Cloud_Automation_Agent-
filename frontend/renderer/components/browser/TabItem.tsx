'use client';

import React from 'react';
import { cn } from '@/lib/utils';
import { truncate } from '@/lib/utils';

interface TabItemProps {
	title: string;
	favicon: string | null;
	active: boolean;
}

export function TabItem({ title, favicon, active }: TabItemProps) {
	return (
		<div
			className={cn(
				'flex items-center gap-2 px-3 py-2 rounded-t text-sm cursor-default select-none',
				active
					? 'bg-background text-text-primary border-t-2 border-primary'
					: 'bg-surface text-text-secondary hover:bg-surface-hover'
			)}
		>
			{favicon && (
				<img src={favicon} alt="" className="w-4 h-4" />
			)}
			<span className="max-w-[200px]">
				{truncate(title, 30)}
			</span>
		</div>
	);
}
