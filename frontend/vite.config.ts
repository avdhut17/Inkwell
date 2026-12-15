import adapter from '@sveltejs/adapter-node';
import { sveltekit } from '@sveltejs/kit/vite';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

// SvelteKit 3: configuration lives here (passed to the sveltekit() plugin),
// not in svelte.config.js — https://svelte.dev/e/kit/config_file_unsupported
export default defineConfig(({ command }) => {
	const dev = command === 'serve';
	return {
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
				// Content Security Policy for the app itself (the FastAPI backend has
				// its own CSP for the fallback pages). 'nonce' mode makes SvelteKit
				// nonce its inline hydration script automatically. 'unsafe-inline'
				// for styles only: Tailwind is precompiled; this covers style attrs.
				csp: {
					mode: 'nonce',
					directives: {
						'default-src': ['self'],
						'script-src': ['self'],
						'style-src': ['self', 'unsafe-inline'],
						'img-src': ['self', 'data:'],
						'font-src': ['self'],
						// ws: only so the Vite dev server's HMR websocket works
						'connect-src': dev ? ['self', 'ws:'] : ['self'],
						'object-src': ['none'],
						'frame-ancestors': ['none'],
						'base-uri': ['self'],
						'form-action': ['self'],
					},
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
	};
});
