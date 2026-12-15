/**
 * InkWell Journal Stores - Svelte 5 runes
 */
import { writable, derived, get } from 'svelte/store';
import { apiRequest, apiStream } from '../api';

// ==================== Types ====================
export interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  reply_to_id: number | null;
}

export interface Theme {
  keyword: string;
  count: number;
  label: string;
}

// ==================== State ====================
export const messagesStore = writable<Message[]>([]);
export const themesStore = writable<Theme[]>([]);
export const draftStore = writable<string>('');
export const editingStore = writable<number | null>(null);
export const deletingStore = writable<number | null>(null);
export const streamingStore = writable<number | null>(null);
export const searchStore = writable<string>('');
export const searchDebouncedStore = writable<string>('');
export const loadingStore = writable<boolean>(false);
export const hasMoreStore = writable<boolean>(true);
export const errorStore = writable<string | null>(null);
export const autosaveStore = writable<boolean>(true);
export const themeStore = writable<'light' | 'dark'>('dark');

// Debounce search to avoid excessive API calls. 500ms: each trigger refetches
// the visible list, so a shorter delay makes typing feel laggy on big journals.
let searchDebounceTimer: ReturnType<typeof setTimeout> | null = null;
searchStore.subscribe((value) => {
  if (searchDebounceTimer) clearTimeout(searchDebounceTimer);
  searchDebounceTimer = setTimeout(() => {
    searchDebouncedStore.set(value);
    loadMessages(false);
  }, 500);
});

// Derived
export const userMessagesStore = derived(messagesStore, ($messages) =>
  $messages.filter(m => m.role === 'user')
);

export const lastUserMessageStore = derived(userMessagesStore, ($userMessages) =>
  $userMessages.length > 0 ? $userMessages[0] : null
);

// ==================== Helpers ====================
export function formatDateGroup(dt: string | Date): string {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const msgDate = new Date(dt);
  msgDate.setHours(0, 0, 0, 0);
  const diff = Math.round((today.getTime() - msgDate.getTime()) / 86400000);

  if (diff === 0) return 'Today';
  if (diff === 1) return 'Yesterday';
  return msgDate.toLocaleDateString(undefined, { month: 'long', day: 'numeric', year: 'numeric' });
}

export function formatTime(dt: string | Date): string {
  return new Date(dt).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit', hour12: true });
}

export function escapeHtml(text: string): string {
  if (typeof document === 'undefined') {
    return text
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ==================== Actions ====================
const PAGE_SIZE = 50;

export async function loadMessages(append = false) {
  if (get(loadingStore) || (!get(hasMoreStore) && append)) return;
  loadingStore.set(true);
  errorStore.set(null);

  try {
    const currentMessages = get(messagesStore);
    const params = new URLSearchParams({
      limit: PAGE_SIZE.toString(),
      offset: append ? currentMessages.length.toString() : '0',
    });

    const search = get(searchStore);
    if (search) params.set('q', search);

    const newMessages = await apiRequest<Message[]>(`/messages?${params}`);

    if (append) {
      messagesStore.update($messages => [...$messages, ...newMessages]);
    } else {
      messagesStore.set(newMessages);
    }

    hasMoreStore.set(newMessages.length === PAGE_SIZE);
  } catch (err) {
    errorStore.set(err instanceof Error ? err.message : 'Failed to load entries');
    console.error('Failed to load messages:', err);
  } finally {
    loadingStore.set(false);
  }
}

export async function loadThemes() {
  try {
    const themes = await apiRequest<Theme[]>('/themes');
    themesStore.set(themes);
  } catch (err) {
    console.error('Failed to load themes:', err);
  }
}

export async function createMessage(role: 'user' | 'assistant', content: string, replyToId?: number) {
  const message = await apiRequest<Message>('/messages', {
    method: 'POST',
    body: JSON.stringify({ role, content: content.trim(), reply_to_id: replyToId }),
  });

  messagesStore.update($messages => [message, ...$messages]);
  return message;
}

export async function updateMessage(id: number, content: string) {
  const updated = await apiRequest<Message>(`/messages/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ content: content.trim() }),
  });

  messagesStore.update($messages =>
    $messages.map(m => (m.id === id ? updated : m))
  );
  return updated;
}

export async function deleteMessage(id: number) {
  await apiRequest(`/messages/${id}`, { method: 'DELETE' });
  messagesStore.update($messages => $messages.filter(m => m.id !== id));
}

export async function streamReply(userMessageId: number) {
  streamingStore.set(userMessageId);

  let fullResponse = '';

  try {
    await apiStream(
      `/messages/${userMessageId}/stream`,
      {},
      (chunk) => {
        fullResponse += chunk;
        // Update the streaming message in real-time
        messagesStore.update($messages => {
          const idx = $messages.findIndex(m => m.reply_to_id === userMessageId && m.role === 'assistant');
          if (idx >= 0) {
            const updated = [...$messages];
            updated[idx] = { ...updated[idx], content: fullResponse };
            return updated;
          }
          // Create temporary streaming message
          return [
            { id: -1, role: 'assistant', content: fullResponse, created_at: new Date().toISOString(), reply_to_id: userMessageId },
            ...$messages,
          ];
        });
      },
      () => {
        streamingStore.set(null);
        loadMessages(false); // Reload to get the saved reply with proper ID
      },
      (err) => {
        console.error('Stream error:', err);
        errorStore.set('Failed to get reply');
        streamingStore.set(null);
      }
    );
  } catch (err) {
    streamingStore.set(null);
    throw err;
  }
}

export async function retryReply(userMessageId: number) {
  // Delete existing reply if any
  const existingReply = get(messagesStore).find((m: Message) => m.reply_to_id === userMessageId && m.role === 'assistant');
  if (existingReply) {
    await deleteMessage(existingReply.id);
  }
  await streamReply(userMessageId);
}

export function clearComposer() {
  draftStore.set('');
  // Also clear localStorage draft
  if (typeof localStorage !== 'undefined') {
    localStorage.removeItem('inkwell_draft');
  }
}

export function loadDraft() {
  if (typeof localStorage !== 'undefined') {
    const saved = localStorage.getItem('inkwell_draft');
    if (saved) draftStore.set(saved);
  }
}

export function saveDraft(content: string) {
  draftStore.set(content);
  if (get(autosaveStore) && typeof localStorage !== 'undefined') {
    localStorage.setItem('inkwell_draft', content);
  }
}

export function setSearch(query: string) {
  searchStore.set(query);
  // Debounced load is handled by searchStore subscription
}

export function openEdit(id: number) {
  editingStore.set(id);
}

export function closeEdit() {
  editingStore.set(null);
}

export function openDelete(id: number) {
  deletingStore.set(id);
}

export function closeDelete() {
  deletingStore.set(null);
}

export function toggleTheme() {
  themeStore.update(current => {
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem('theme', next);
    }
    return next;
  });
}

// Initialize theme from localStorage on load
export function initTheme() {
  if (typeof localStorage !== 'undefined') {
    const saved = localStorage.getItem('theme') as 'light' | 'dark' | null;
    if (saved) {
      themeStore.set(saved);
      document.documentElement.setAttribute('data-theme', saved);
    }
  }
}