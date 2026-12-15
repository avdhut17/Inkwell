import type { PageServerLoad } from './$types';

// Backend URL for SSR (must match server.js proxy target)
const BACKEND_URL = 'http://127.0.0.1:5000/api';

// SSR load function - fetches messages on server for consistent hydration
export const load: PageServerLoad = async ({ url }) => {
	const limit = 50;
	const offset = 0;
	const search = url.searchParams.get('q') || '';

	const params = new URLSearchParams({
		limit: limit.toString(),
		offset: offset.toString(),
	});
	if (search) params.set('q', search);

	const res = await fetch(`${BACKEND_URL}/messages?${params}`);
	const messages = await res.json();

	const themesRes = await fetch(`${BACKEND_URL}/themes`);
	const themes = await themesRes.json();

	return { messages, themes, search };
};