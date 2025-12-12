'use client';

import React from 'react';
import { useUIStore } from '@/stores/uiStore';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/Card';

export function ConfirmDialog() {
	const { showConfirmDialog, confirmDialogMessage, executeConfirm, cancelConfirm } = useUIStore();

	if (!showConfirmDialog) return null;

	return (
		<div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
			<Card className="w-full max-w-md">
				<CardHeader>
					<CardTitle>Confirm Action</CardTitle>
				</CardHeader>
				<CardContent>
					<p className="text-text-primary whitespace-pre-wrap">
						{confirmDialogMessage || 'Are you sure?'}
					</p>
				</CardContent>
				<CardFooter className="flex gap-2">
					<Button variant="secondary" onClick={cancelConfirm} className="flex-1">
						Cancel
					</Button>
					<Button variant="primary" onClick={executeConfirm} className="flex-1">
						Confirm
					</Button>
				</CardFooter>
			</Card>
		</div>
	);
}
