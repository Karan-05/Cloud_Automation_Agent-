'use client';

import React from 'react';
import type { Screenshot } from '@/types/task';
import { formatTime } from '@/lib/utils';

interface ScreenshotItemProps {
	screenshot: Screenshot;
}

export function ScreenshotItem({ screenshot }: ScreenshotItemProps) {
	return (
		<div className="flex-shrink-0 w-64">
			<img
				src={screenshot.url}
				alt={screenshot.caption}
				className="w-full h-auto rounded border border-border"
			/>
			<p className="text-xs text-text-secondary mt-1">{screenshot.caption}</p>
			<p className="text-xs text-text-tertiary">{formatTime(screenshot.timestamp)}</p>
		</div>
	);
}
