import { render, RenderOptions } from '@testing-library/svelte';
import { writable, get } from 'svelte/store';
import type { Message, Theme } from '$lib/stores/journal';

// Test store helpers
export function createTestStores() {
  const messages = writable<Message[]>([]);
  const themes = writable<Theme[]>([]);
  const draft = writable('');
  const editing = writable<number | null>(null);
  const deleting = writable<number | null>(null);
  const streaming = writable<number | null>(null);
  const search = writable('');
  const loading = writable(false);
  const hasMore = writable(true);
  const error = writable<string | null>(null);
  const autosave = writable(true);

  return { messages, themes, draft, editing, deleting, streaming, search, loading, hasMore, error, autosave };
}

// Render with providers
export function renderWithStores<T extends Record<string, any>>(
  component: any,
  props: T = {} as T,
  options: RenderOptions<T> = {}
) {
  const stores = createTestStores();
  return {
    ...render(component, { props: { ...props, stores }, ...options }),
    stores,
    getStores: () => stores,
  };
}

// Wait for store update
export function waitForStore<T>(store: { subscribe: (fn: (v: T) => void) => () => void }, predicate: (v: T) => boolean, timeout = 1000): Promise<T> {
  return new Promise((resolve, reject) => {
    const unsubscribe = store.subscribe((value) => {
      if (predicate(value)) {
        unsubscribe();
        resolve(value);
      }
    });
    setTimeout(() => { unsubscribe(); reject(new Error('Timeout waiting for store')); }, timeout);
  });
}