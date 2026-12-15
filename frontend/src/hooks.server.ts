import type { Handle } from '@sveltejs/kit/hooks';

// Security headers for every response, mirroring the backend's posture.
// (CSP itself is configured in vite.config.ts `kit.csp` so SvelteKit can
// nonce its hydration script; these are the headers CSP doesn't cover.)
export const handle: Handle = async ({ event, resolve }) => {
	const response = await resolve(event);
	response.headers.set('X-Content-Type-Options', 'nosniff');
	response.headers.set('X-Frame-Options', 'DENY');
	response.headers.set('Referrer-Policy', 'same-origin');
	response.headers.set('Permissions-Policy', 'camera=(), microphone=(), geolocation=()');
	response.headers.set('Cross-Origin-Opener-Policy', 'same-origin');
	return response;
};
