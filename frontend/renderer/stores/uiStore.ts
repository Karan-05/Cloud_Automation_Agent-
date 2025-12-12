import { create } from 'zustand';

interface UIState {
	showLoginModal: boolean;
	showErrorModal: boolean;
	errorMessage: string | null;
	showConfirmDialog: boolean;
	confirmDialogMessage: string | null;
	confirmDialogCallback: (() => void) | null;
}

interface UIStore extends UIState {
	setShowLoginModal: (show: boolean) => void;
	setShowErrorModal: (show: boolean) => void;
	setErrorMessage: (message: string | null) => void;
	showError: (message: string) => void;
	setShowConfirmDialog: (show: boolean) => void;
	showConfirm: (message: string, callback: () => void) => void;
	executeConfirm: () => void;
	cancelConfirm: () => void;
}

export const useUIStore = create<UIStore>((set, get) => ({
	showLoginModal: false,
	showErrorModal: false,
	errorMessage: null,
	showConfirmDialog: false,
	confirmDialogMessage: null,
	confirmDialogCallback: null,

	setShowLoginModal: (show) => set({ showLoginModal: show }),

	setShowErrorModal: (show) => set({ showErrorModal: show }),

	setErrorMessage: (message) => set({ errorMessage: message }),

	showError: (message) =>
		set({
			errorMessage: message,
			showErrorModal: true,
		}),

	setShowConfirmDialog: (show) => set({ showConfirmDialog: show }),

	showConfirm: (message, callback) =>
		set({
			confirmDialogMessage: message,
			confirmDialogCallback: callback,
			showConfirmDialog: true,
		}),

	executeConfirm: () => {
		const callback = get().confirmDialogCallback;
		if (callback) callback();
		set({
			showConfirmDialog: false,
			confirmDialogMessage: null,
			confirmDialogCallback: null,
		});
	},

	cancelConfirm: () =>
		set({
			showConfirmDialog: false,
			confirmDialogMessage: null,
			confirmDialogCallback: null,
		}),
}));
