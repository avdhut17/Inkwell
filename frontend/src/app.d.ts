/// <reference types="@sveltejs/kit" />

declare module '$app/env' {
	export const browser: boolean;
	export const building: boolean;
	export const dev: boolean;
	export const prerelease: boolean;
	export const version: string;
}

declare module '$app/navigation' {
	export type BeforeNavigateEvent = {
		type: 'before';
		from: { url: URL; route: { id: string | null } } | null;
		to: { url: URL; route: { id: string | null } };
		cancel: () => void;
	};

	export type AfterNavigateEvent = {
		type: 'after';
		from: { url: URL; route: { id: string | null } } | null;
		to: { url: URL; route: { id: string | null } };
	};

	export function goto(href: string, opts?: { replaceState?: boolean; keepFocus?: boolean; noscroll?: boolean }): Promise<void>;
	export function invalidate(path?: string): void;
	export function invalidateAll(): void;
}

declare module '$app/state' {
	export type Page = {
		url: URL;
		params: Record<string, string>;
		route: { id: string | null };
		status: number;
		error: { message: string } | null;
		data: Record<string, any>;
		state: Record<string, any>;
		form: any;
	};

	export const page: Page;
	export const navigating: {
		from: { url: URL; route: { id: string | null } } | null;
		to: { url: URL; route: { id: string | null } } | null;
		type: string;
	};
}

export {};
