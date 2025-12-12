'use client';

import React from 'react';
import type { Screenshot } from '@/types/task';
import { ScreenshotItem } from './ScreenshotItem';
import { ScrollArea } from '@/components/ui/ScrollArea';

interface ScreenshotFlowProps {
	screenshots: Screenshot[];
}

export function ScreenshotFlow({ screenshots }: ScreenshotFlowProps) {
	if (screenshots.length === 0) {
		return <p className="text-sm text-text-secondary">No screenshots available</p>;
	}

	return (
		<ScrollArea className="w-full">
			<div className="flex gap-4 pb-2">
				{screenshots.map((screenshot) => (
					<ScreenshotItem key={screenshot.id} screenshot={screenshot} />
				))}
			</div>
		</ScrollArea>
	);
}
