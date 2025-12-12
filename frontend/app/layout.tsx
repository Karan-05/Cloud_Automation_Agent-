import type { Metadata } from 'next';
import './globals.css';
import '@/styles/themes/dark.css';

export const metadata: Metadata = {
	title: 'Cloud Console Manager',
	description: 'Cloud Console Automation System - Electron + Next.js Frontend',
};

export default function RootLayout({
	children,
}: {
	children: React.ReactNode;
}) {
	return (
		<html lang="en" className="theme-dark">
			<body className="font-sans">
				{children}
			</body>
		</html>
	);
}
