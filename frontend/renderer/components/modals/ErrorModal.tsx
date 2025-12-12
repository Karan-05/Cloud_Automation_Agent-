'use client';

import React from 'react';
import { useUIStore } from '@/stores/uiStore';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/Card';

export function ErrorModal() {
	const { showErrorModal, errorMessage, setShowErrorModal } = useUIStore();

	if (!showErrorModal) return null;

	return (
		<div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
			<Card className="w-full max-w-md border-error">
				<CardHeader>
					<CardTitle className="flex items-center gap-2">
						<span className="text-error">❌</span>
						Error
					</CardTitle>
				</CardHeader>
				<CardContent>
					<p className="text-text-primary whitespace-pre-wrap">
						{errorMessage || 'An unknown error occurred'}
					</p>
				</CardContent>
				<CardFooter>
					<Button
						variant="error"
						onClick={() => setShowErrorModal(false)}
						className="w-full"
					>
						Dismiss
					</Button>
				</CardFooter>
			</Card>
		</div>
	);
}
