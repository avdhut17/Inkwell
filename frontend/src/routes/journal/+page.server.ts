import type { PageServerLoad } from './$types';

// Backend URL for SSR (must match server.js / vite.config.ts proxy target)
const BACKEND_URL = 'http://127.0.0.1:5000/api';

const EMPTY = { messages: [], themes: [] };

// SSR load function - fetches messages on server for consistent hydration.
// If the backend is down, render an empty journal with a flag the page uses
// to show a "backend unreachable" banner, instead of a bare 500.
export const load: PageServerLoad = async ({ url }) => {
	const limit = 50;
	const offset = 0;
	const search = url.searchParams.get('q') || '';

	const params = new URLSearchParams({
		limit: limit.toString(),
		offset: offset.toString(),
	});
	if (search) params.set('q', search);

	try {
		const [messagesRes, themesRes] = await Promise.all([
			fetch(`${BACKEND_URL}/messages?${params}`),
			fetch(`${BACKEND_URL}/themes`),
		]);
		if (!messagesRes.ok || !themesRes.ok) throw new Error('Backend responded with an error');
		const messages = await messagesRes.json();
		const themes = await themesRes.json();
		return { messages, themes, search, backendDown: false };
	} catch {
		return { ...EMPTY, search, backendDown: true };
	}
};
