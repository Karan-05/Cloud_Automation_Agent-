'use client';

import React from 'react';
import { useUIStore } from '@/stores/uiStore';
import { useSessionStore } from '@/stores/sessionStore';
import { Button } from '@/components/ui/Button';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/Card';

export function LoginPrompt() {
	const { showLoginModal, setShowLoginModal } = useUIStore();
	const { confirmLogin } = useSessionStore();

	const handleConfirm = () => {
		confirmLogin();
		setShowLoginModal(false);
	};

	if (!showLoginModal) return null;

	return (
		<div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
			<Card className="w-full max-w-md">
				<CardHeader>
					<CardTitle>Login Required</CardTitle>
				</CardHeader>
				<CardContent>
					<p className="text-text-secondary">
						Please log into Google Cloud Console in the browser view on the left.
						Once you've completed the login process, click the button below to continue.
					</p>
				</CardContent>
				<CardFooter>
					<Button variant="primary" onClick={handleConfirm} className="w-full">
						I've Logged In
					</Button>
				</CardFooter>
			</Card>
		</div>
	);
}
