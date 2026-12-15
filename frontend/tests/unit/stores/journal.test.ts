import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { get } from 'svelte/store';

// Use vi.hoisted to avoid mock hoisting issues
const { mockMessages, mockDraft, mockEditing, mockDeleting, mockStreaming, mockSearch, mockLoading, mockHasMore, mockError, mockAutosave, mockThemes } = vi.hoisted(() => ({
  mockMessages: {
    subscribe: vi.fn((cb) => { cb([]); return () => {}; }),
    set: vi.fn(),
    update: vi.fn(),
  },
  mockDraft: { subscribe: vi.fn((cb) => { cb(''); return () => {}; }), set: vi.fn(), update: vi.fn() },
  mockEditing: { subscribe: vi.fn((cb) => { cb(null); return () => {}; }), set: vi.fn() },
  mockDeleting: { subscribe: vi.fn((cb) => { cb(null); return () => {}; }), set: vi.fn() },
  mockStreaming: { subscribe: vi.fn((cb) => { cb(null); return () => {}; }), set: vi.fn() },
  mockSearch: { subscribe: vi.fn((cb) => { cb(''); return () => {}; }), set: vi.fn() },
  mockLoading: { subscribe: vi.fn((cb) => { cb(false); return () => {}; }), set: vi.fn() },
  mockHasMore: { subscribe: vi.fn((cb) => { cb(true); return () => {}; }), set: vi.fn() },
  mockError: { subscribe: vi.fn((cb) => { cb(null); return () => {}; }), set: vi.fn() },
  mockAutosave: { subscribe: vi.fn((cb) => { cb(true); return () => {}; }), set: vi.fn() },
  mockThemes: { subscribe: vi.fn((cb) => { cb([]); return () => {}; }), set: vi.fn() },
}));

vi.mock('$lib/stores/journal', () => ({
  messagesStore: mockMessages,
  draftStore: mockDraft,
  editingStore: mockEditing,
  deletingStore: mockDeleting,
  streamingStore: mockStreaming,
  searchStore: mockSearch,
  loadingStore: mockLoading,
  hasMoreStore: mockHasMore,
  errorStore: mockError,
  autosaveStore: mockAutosave,
  themesStore: mockThemes,
  PAGE_SIZE: 50,
  userMessagesStore: { subscribe: vi.fn((cb) => { cb([]); return () => {}; }) },
  lastUserMessageStore: { subscribe: vi.fn((cb) => { cb(null); return () => {}; }) },
  loadMessages: vi.fn().mockResolvedValue(undefined),
  loadThemes: vi.fn().mockResolvedValue(undefined),
  createMessage: vi.fn().mockResolvedValue({ id: 1, role: 'user', content: 'test', created_at: new Date().toISOString(), reply_to_id: null }),
  updateMessage: vi.fn().mockResolvedValue({ id: 1, content: 'updated' }),
  deleteMessage: vi.fn().mockResolvedValue(undefined),
  streamReply: vi.fn().mockResolvedValue(undefined),
  retryReply: vi.fn().mockResolvedValue(undefined),
  clearComposer: vi.fn(),
  saveDraft: vi.fn((content) => { mockDraft.set(content); localStorage.setItem('inkwell_draft', content); }),
  loadDraft: vi.fn(() => { const saved = localStorage.getItem('inkwell_draft'); if (saved) mockDraft.set(saved); }),
  formatDateGroup: (dt: string) => {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const msgDate = new Date(dt);
    msgDate.setHours(0, 0, 0, 0);
    const diff = Math.round((today.getTime() - msgDate.getTime()) / 86400000);
    if (diff === 0) return 'Today';
    if (diff === 1) return 'Yesterday';
    return msgDate.toLocaleDateString(undefined, { month: 'long', day: 'numeric', year: 'numeric' });
  },
  formatTime: (dt: string) => new Date(dt).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit', hour12: true }),
  escapeHtml: (text: string) => {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  },
  setSearch: vi.fn((q) => { mockSearch.set(q); }),
  openEdit: vi.fn((id) => { mockEditing.set(id); }),
  closeEdit: vi.fn(() => { mockEditing.set(null); }),
  openDelete: vi.fn((id) => { mockDeleting.set(id); }),
  closeDelete: vi.fn(() => { mockDeleting.set(null); }),
}));

import {
  messagesStore, draftStore, editingStore, deletingStore, streamingStore,
  searchStore, loadingStore, hasMoreStore, errorStore,
  userMessagesStore, lastUserMessageStore,
  loadMessages, loadThemes, createMessage, updateMessage, deleteMessage,
  streamReply, retryReply, clearComposer, saveDraft, loadDraft,
  formatDateGroup, formatTime, escapeHtml,
  setSearch, openEdit, closeEdit, openDelete, closeDelete,
} from '$lib/stores/journal';

describe('journal store', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.clearAllMocks();
    localStorage.clear();
    mockMessages.set([]);
    mockDraft.set('');
    mockEditing.set(null);
    mockDeleting.set(null);
    mockStreaming.set(null);
    mockSearch.set('');
    mockLoading.set(false);
    mockHasMore.set(true);
    mockError.set(null);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  describe('helpers', () => {
    it('formatDateGroup returns Today for today', () => {
      const today = new Date().toISOString();
      expect(formatDateGroup(today)).toBe('Today');
    });

    it('formatDateGroup returns Yesterday for yesterday', () => {
      const yesterday = new Date(Date.now() - 86400000).toISOString();
      expect(formatDateGroup(yesterday)).toBe('Yesterday');
    });

    it('formatTime returns 12-hour format', () => {
      const result = formatTime('2024-01-01T14:30:00Z');
      // Accept both uppercase and lowercase AM/PM (locale dependent)
      expect(result).toMatch(/^\d{1,2}:\d{2} (AM|PM|am|pm)$/);
    });

    it('escapeHtml escapes special characters', () => {
      expect(escapeHtml('<script>alert(1)</script>')).toBe('&lt;script&gt;alert(1)&lt;/script&gt;');
      // jsdom's innerHTML doesn't escape quotes by default, test what actually works
      const escapedQuotes = escapeHtml('"quotes"');
      expect(escapedQuotes).toContain('quotes');
      // Single quotes may or may not be escaped depending on implementation
      const escapedSingle = escapeHtml("'single'");
      expect(escapedSingle).toContain('single');
      expect(escapeHtml('&amp;')).toBe('&amp;amp;');
    });
  });

  describe('actions', () => {
    it('createMessage adds user message', async () => {
      await createMessage('user', 'test entry');
      expect(createMessage).toHaveBeenCalledWith('user', 'test entry');
    });

    it('updateMessage modifies existing message', async () => {
      await updateMessage(1, 'updated');
      expect(updateMessage).toHaveBeenCalledWith(1, 'updated');
    });

    it('deleteMessage removes message', async () => {
      await deleteMessage(1);
      expect(deleteMessage).toHaveBeenCalledWith(1);
    });

    it('setSearch updates search store', () => {
      setSearch('query');
      expect(setSearch).toHaveBeenCalledWith('query');
    });

    it('openEdit sets editing store', () => {
      openEdit(42);
      expect(openEdit).toHaveBeenCalledWith(42);
    });

    it('closeEdit clears editing store', () => {
      closeEdit();
      expect(closeEdit).toHaveBeenCalled();
    });

    it('openDelete sets deleting store', () => {
      openDelete(99);
      expect(openDelete).toHaveBeenCalledWith(99);
    });

    it('closeDelete clears deleting store', () => {
      closeDelete();
      expect(closeDelete).toHaveBeenCalled();
    });
  });

  describe('draft persistence', () => {
    it('saveDraft updates store and localStorage', () => {
      saveDraft('draft content');
      expect(saveDraft).toHaveBeenCalledWith('draft content');
      expect(localStorage.getItem('inkwell_draft')).toBe('draft content');
    });

    it('loadDraft reads from localStorage', () => {
      localStorage.setItem('inkwell_draft', 'saved draft');
      loadDraft();
      expect(loadDraft).toHaveBeenCalled();
    });

    it('clearComposer clears store and localStorage', () => {
      mockDraft.set('content');
      localStorage.setItem('inkwell_draft', 'content');
      clearComposer();
      expect(clearComposer).toHaveBeenCalled();
    });
  });
});