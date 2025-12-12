import { useRef, useEffect, useCallback } from 'react';
import { useElectron } from './useElectron';
import { debounce } from '@/lib/utils';

export function useBrowserView() {
	const containerRef = useRef<HTMLDivElement>(null);
	const { isElectron, updateBrowserBounds, forwardClick } = useElectron();

	const updateBounds = useCallback(() => {
		if (!isElectron || !containerRef.current) return;

		const rect = containerRef.current.getBoundingClientRect();
		updateBrowserBounds(rect);
	}, [isElectron, updateBrowserBounds]);

	// Debounced version for resize events
	const debouncedUpdateBounds = useCallback(debounce(updateBounds, 100), [updateBounds]);

	useEffect(() => {
		if (!isElectron) return;

		// Initial bounds update
		updateBounds();

		// Update bounds on window resize
		window.addEventListener('resize', debouncedUpdateBounds);

		return () => {
			window.removeEventListener('resize', debouncedUpdateBounds);
		};
	}, [isElectron, updateBounds, debouncedUpdateBounds]);

	const handleClick = useCallback(
		async (event: React.MouseEvent<HTMLDivElement>) => {
			if (!isElectron || !containerRef.current) return;

			const rect = containerRef.current.getBoundingClientRect();
			const x = event.clientX - rect.left;
			const y = event.clientY - rect.top;

			await forwardClick(x, y);
		},
		[isElectron, forwardClick]
	);

	return {
		containerRef,
		handleClick,
	};
}
