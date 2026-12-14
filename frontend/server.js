/**
 * Custom production server for SvelteKit with API proxy to backend.
 * Run with: node server.js
 * 
 * This proxies /api requests to the backend on port 5000,
 * while serving the SvelteKit app for all other routes.
 */
import { createServer } from 'node:http';
import { createProxyMiddleware } from 'http-proxy-middleware';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

// Import the built SvelteKit app
import { handler } from './build/handler.js';

const BACKEND_URL = 'http://127.0.0.1:5001';
const FRONTEND_PORT = 3000;

// Create proxy middleware for API routes
const apiProxy = createProxyMiddleware({
	target: BACKEND_URL,
	changeOrigin: true,
	logLevel: 'warn',
});

// Wrap SvelteKit handler to add proxy
function createRequestHandler() {
	return async (req, res) => {
		const url = req.url || '';
		
		// Proxy API requests to backend
		if (url.startsWith('/api/') || url === '/api') {
			return apiProxy(req, res, () => {});
		}
		
		// Let SvelteKit handle everything else (including its own static assets)
		return handler(req, res);
	};
}

const server = createServer(createRequestHandler());

server.listen(FRONTEND_PORT, () => {
	console.log(`> InkWell frontend running on http://127.0.0.1:${FRONTEND_PORT}`);
	console.log(`> Proxying /api to ${BACKEND_URL}`);
});