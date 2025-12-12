/** @type {import('tailwindcss').Config} */
module.exports = {
	content: [
		'./app/**/*.{js,ts,jsx,tsx,mdx}',
		'./renderer/components/**/*.{js,ts,jsx,tsx,mdx}',
	],
	theme: {
		extend: {
			colors: {
				background: '#0f0f0f',
				surface: '#1a1a1a',
				border: '#2a2a2a',
				primary: '#3b82f6',
				success: '#22c55e',
				warning: '#eab308',
				error: '#ef4444',
				'text-primary': '#ffffff',
				'text-secondary': '#9ca3af',
			},
			fontFamily: {
				sans: ['Inter', 'sans-serif'],
			},
		},
	},
	plugins: [],
};
