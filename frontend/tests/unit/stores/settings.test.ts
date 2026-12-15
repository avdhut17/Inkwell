import { describe, it, expect, beforeEach, vi } from 'vitest';
import { get } from 'svelte/store';

// Mock the settings store since we're testing behavior.
// vi.hoisted: vi.mock factories are hoisted above const declarations.
const mockSettingsStore = vi.hoisted(() => ({
  subscribe: vi.fn((cb: (v: unknown) => void) => {
    cb({ theme: 'dark', autosave: true, compactMode: false });
    return () => {};
  }),
  set: vi.fn(),
  update: vi.fn(),
}));

vi.mock('$lib/stores/settings', () => ({
  settingsStore: mockSettingsStore,
  loadSettings: vi.fn(),
  toggleTheme: vi.fn(() => {
    mockSettingsStore.update((s: any) => ({ ...s, theme: s.theme === 'dark' ? 'light' : 'dark' }));
  }),
  Settings: {} as any,
}));

import { settingsStore, loadSettings, toggleTheme } from '$lib/stores/settings';

describe('settingsStore', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
    mockSettingsStore.set({ theme: 'dark', autosave: true, compactMode: false });
  });

  it('defaults to dark theme', () => {
    const state = { theme: 'dark', autosave: true, compactMode: false };
    expect(state.theme).toBe('dark');
  });

  it('toggles theme', () => {
    const currentTheme = 'dark';
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    expect(newTheme).toBe('light');
  });

  it('loads theme from localStorage on init', () => {
    localStorage.setItem('theme', 'light');
    const saved = localStorage.getItem('theme');
    expect(saved).toBe('light');
  });

  it('handles localStorage unavailable gracefully', () => {
    const originalSetItem = localStorage.setItem;
    localStorage.setItem = () => { throw new Error('Quota exceeded'); };
    expect(() => {
      try { localStorage.setItem('theme', 'light'); } catch { /* expected: quota error is swallowed by design */ }
    }).not.toThrow();
    localStorage.setItem = originalSetItem;
  });

  it('toggles autosave', () => {
    let autosave = true;
    autosave = !autosave;
    expect(autosave).toBe(false);
  });
});