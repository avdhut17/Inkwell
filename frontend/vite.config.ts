import adapter from '@sveltejs/adapter-node';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

// SvelteKit 3: configuration lives here (passed to the sveltekit() plugin),
// not in svelte.config.js — https://svelte.dev/e/kit/config_file_unsupported
export default defineConfig({
	plugins: [
		sveltekit({
			preprocess: vitePreprocess(),
			adapter: adapter({
				out: 'build',
				precompress: false,
				envPrefix: 'INKWELL_',
			}),
			alias: {
				$lib: 'src/lib',
			},
		}),
	],
	server: {
		port: 5173,
		proxy: {
			'/api': {
				target: 'http://127.0.0.1:5000',
				changeOrigin: true,
			},
			'/static': {
				target: 'http://127.0.0.1:5000',
				changeOrigin: true,
			},
		},
	},
});
