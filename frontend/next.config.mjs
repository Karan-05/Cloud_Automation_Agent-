import path from 'path';

/** @type {import('next').NextConfig} */
const nextConfig = {
	output: 'export',
	distDir: '.next',
	images: {
		unoptimized: true,
	},
	webpack: (config, { isServer }) => {
		if (!isServer) {
			config.target = 'electron-renderer';
		}

		config.resolve = config.resolve || {};
		config.resolve.alias = {
			...(config.resolve.alias || {}),
			'@': path.resolve(process.cwd(), 'renderer'),
		};

		return config;
	},
};

export default nextConfig;
