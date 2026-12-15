import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/svelte';
import ThemeNav from '$lib/components/ThemeNav.svelte';
import { themesStore } from '$lib/stores/journal';

// Mock the themes store
vi.mock('$lib/stores/journal', () => ({
  themesStore: { subscribe: vi.fn((cb) => { cb([]); return () => {}; }) },
}));

describe('ThemeNav', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    (themesStore.subscribe as any).mockImplementation((cb) => { cb([]); return () => {}; });
  });

  it('shows "No recurring threads yet" when empty', () => {
    render(ThemeNav);
    expect(screen.getByText('No recurring threads yet')).toBeInTheDocument();
  });

  it('shows "Recurring threads:" label when themes exist', () => {
    (themesStore.subscribe as any).mockImplementation((cb) => { cb([{ keyword: 'work', count: 3, label: 'Work' }]); return () => {}; });
    render(ThemeNav);
    expect(screen.getByText('Recurring threads:')).toBeInTheDocument();
    expect(screen.getByText('Work (3)')).toBeInTheDocument();
  });

  it('renders multiple theme pills', () => {
    (themesStore.subscribe as any).mockImplementation((cb) => { 
      cb([
        { keyword: 'work', count: 3, label: 'Work' },
        { keyword: 'sleep', count: 2, label: 'Sleep' },
      ]); 
      return () => {}; 
    });
    render(ThemeNav);
    expect(screen.getByText('Work (3)')).toBeInTheDocument();
    expect(screen.getByText('Sleep (2)')).toBeInTheDocument();
  });
});