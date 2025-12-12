'use client';

import React from 'react';
import Link from 'next/link';
import { Button } from '@/components/ui/Button';

export function HistoryButton() {
	return (
		<Link href="/history">
			<Button size="sm" variant="ghost">
				📋 History
			</Button>
		</Link>
	);
}
