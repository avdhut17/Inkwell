/**
 * InkWell Frontend - Vanilla JS with SSE streaming
 * Handles: journal entries, AI streaming, drafts, edit/delete, search, themes
 */
(function() {
  'use strict';

  // ==================== State ====================
  const state = {
    messages: [],
    themes: [],
    draft: '',
    editingId: null,
    deletingId: null,
    streamingId: null,
    searchQuery: '',
    hiddenCount: 0,
    loading: false,
    page: 0,
    pageSize: 50,
    hasMore: true,
  };

  // ==================== DOM Elements ====================
  const els = {
    // Main containers
    emptyState: document.getElementById('empty-state'),
    entriesContainer: document.getElementById('entries-container'),
    entriesList: document.getElementById('entries-list'),
    loadMoreContainer: document.getElementById('load-more-container'),
    loadMoreBtn: document.getElementById('load-more-btn'),

    // Composer
    composerForm: document.getElementById('composer-form'),
    composerInput: document.getElementById('composer-input'),
    charCount: document.getElementById('char-count'),
    submitBtn: document.getElementById('submit-btn'),
    retryBtn: document.getElementById('retry-btn'),
    draftStatus: document.getElementById('draft-status'),
    saveDraftCheckbox: document.getElementById('save-draft'),

    // Themes
    themesNav: document.getElementById('themes-nav'),
    themesLoading: document.getElementById('themes-loading'),

    // Modals
    editModal: document.getElementById('edit-modal'),
    editForm: document.getElementById('edit-form'),
    editInput: document.getElementById('edit-input'),
    editCancel: document.getElementById('edit-cancel'),
    editSave: document.getElementById('edit-save'),

    deleteModal: document.getElementById('delete-modal'),
    deleteCancel: document.getElementById('delete-cancel'),
    deleteConfirm: document.getElementById('delete-confirm'),

    // Theme toggle
    themeToggle: document.getElementById('theme-toggle'),
    iconSun: document.getElementById('icon-sun'),
    iconMoon: document.getElementById('icon-moon'),

    // Starters
    starterBtns: document.querySelectorAll('.starter-btn'),
  };

  // ==================== Utilities ====================
  const api = {
    base: '',

    async request(path, options = {}) {
      const headers = {
        'Content-Type': 'application/json',
        ...options.headers,
      };
      const res = await fetch(this.base + path, { ...options, headers });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || `HTTP ${res.status}`);
      }
      return res.json();
    },

    async stream(path, onChunk, onDone, onError) {
      const res = await fetch(this.base + path, { method: 'POST' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        onError(new Error(err.detail || `HTTP ${res.status}`));
        return;
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let lastData = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        // Parse SSE
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6);
            lastData = data;
            if (data === '[DONE]') {
              onDone();
              return;
            }
            onChunk(data);
          } else if (line.startsWith('event: done')) {
            onDone();
            return;
          } else if (line.startsWith('event: error')) {
            onError(new Error(lastData || 'Stream failed'));
            return;
          }
        }
      }
    },

    messages: {
      list: (params = {}) => api.request('/api/messages?' + new URLSearchParams(params)),
      create: (data) => api.request('/api/messages', { method: 'POST', body: JSON.stringify(data) }),
      get: (id) => api.request(`/api/messages/${id}`),
      update: (id, data) => api.request(`/api/messages/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
      delete: (id) => api.request(`/api/messages/${id}`, { method: 'DELETE' }),
      retry: (id) => api.request(`/api/messages/${id}/retry`, { method: 'POST' }),
      stream: (id, onChunk, onDone, onError) => api.stream(`/api/messages/${id}/stream`, onChunk, onDone, onError),
    },

    themes: {
      list: () => api.request('/api/themes'),
    },

    export: () => {
      window.location.href = '/api/export';
    },

    health: () => api.request('/api/health'),
  };

  // ==================== Date/Time Formatting ====================
  function formatDateGroup(dt) {
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    const msgDate = new Date(dt);
    msgDate.setHours(0, 0, 0, 0);
    const diff = Math.round((today - msgDate) / 86400000);

    if (diff === 0) return 'Today';
    if (diff === 1) return 'Yesterday';
    return msgDate.toLocaleDateString(undefined, { month: 'long', day: 'numeric', year: 'numeric' });
  }

  function formatTime(dt) {
    return new Date(dt).toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit', hour12: true });
  }

  function toRoman(num) {
    const roman = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X'];
    return roman[num - 1] || num;
  }

  // ==================== Theme Management ====================
  function initTheme() {
    const saved = localStorage.getItem('theme') || 'dark';
    document.documentElement.setAttribute('data-theme', saved);
    updateThemeIcons(saved);
  }

  function updateThemeIcons(theme) {
    if (theme === 'light') {
      els.iconSun.classList.remove('hidden');
      els.iconMoon.classList.add('hidden');
      els.themeToggle.setAttribute('aria-pressed', 'true');
    } else {
      els.iconSun.classList.add('hidden');
      els.iconMoon.classList.remove('hidden');
      els.themeToggle.setAttribute('aria-pressed', 'false');
    }
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('theme', next);
    updateThemeIcons(next);
  }

  // ==================== Draft Management ====================
  const DRAFT_KEY = 'inkwell_draft';

  function loadDraft() {
    try {
      const saved = localStorage.getItem(DRAFT_KEY);
      if (saved) {
        state.draft = saved;
        els.composerInput.value = saved;
        updateCharCount();
        showDraftStatus('Draft restored');
      }
    } catch (e) {
      console.warn('Failed to load draft:', e);
    }
  }

  function saveDraft() {
    if (!els.saveDraftCheckbox.checked) return;
    try {
      localStorage.setItem(DRAFT_KEY, state.draft);
      showDraftStatus('Draft saved');
    } catch (e) {
      console.warn('Failed to save draft:', e);
    }
  }

  function clearDraft() {
    state.draft = '';
    try {
      localStorage.removeItem(DRAFT_KEY);
    } catch (e) {}
  }

  function showDraftStatus(msg) {
    els.draftStatus.textContent = msg;
    els.draftStatus.classList.remove('hidden');
    setTimeout(() => els.draftStatus.classList.add('hidden'), 2000);
  }

  function updateCharCount() {
    const len = state.draft.length;
    els.charCount.textContent = len;
    els.charCount.style.color = len > 11000 ? 'var(--color-ember)' : len > 10000 ? 'var(--color-patina)' : 'var(--color-fog)';
  }

  // ==================== Rendering ====================
  function renderThemes(themes) {
    state.themes = themes;
    els.themesLoading.classList.add('hidden');

    if (themes.length === 0) {
      els.themesNav.innerHTML += '<span class="text-fog/50 text-sm">No recurring themes yet</span>';
      return;
    }

    themes.forEach(t => {
      const pill = document.createElement('span');
      pill.className = 'theme-pill';
      pill.textContent = `${t.label} (${t.count})`;
      els.themesNav.appendChild(pill);
    });
  }

  function createDateTab(dateLabel) {
    const tab = document.createElement('div');
    tab.className = 'date-tab';
    tab.textContent = dateLabel;
    return tab;
  }

  function createMessageElement(msg, isStreaming = false) {
    const wrapper = document.createElement('div');
    wrapper.className = 'entry-item animate-rise';
    wrapper.dataset.id = msg.id;
    wrapper.dataset.role = msg.role;

    const isUser = msg.role === 'user';
    const timeStr = formatTime(msg.created_at);

    // Check for replies
    const replies = state.messages.filter(m => m.reply_to_id === msg.id);
    const hasReply = replies.length > 0;
    const reply = replies[0];

    wrapper.innerHTML = `
      <article class="${isUser ? 'message-user' : 'message-assistant'} ${isStreaming ? 'streaming' : ''}" data-message-id="${msg.id}">
        <header class="flex items-baseline justify-between gap-2 mb-2">
          <time class="text-fog/60 text-xs font-medium" datetime="${escapeHtml(msg.created_at)}">${timeStr}</time>
          <div class="flex items-center gap-1">
            ${isUser && !hasReply ? `
              <button type="button" class="retry-single-btn p-1.5 rounded-lg hover:bg-well/50 transition-colors text-fog/50 hover:text-patina" aria-label="Ask for a reply" title="Ask for a reply">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
              </button>
            ` : ''}
            ${isUser ? `
              <button type="button" class="edit-btn p-1.5 rounded-lg hover:bg-well/50 transition-colors text-fog/50 hover:text-patina" aria-label="Edit entry" title="Edit">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
              </button>
              <button type="button" class="delete-btn p-1.5 rounded-lg hover:bg-well/50 transition-colors text-fog/50 hover:text-ember" aria-label="Delete entry" title="Delete">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
              </button>
            ` : ''}
          </div>
        </header>
        <div class="message-content prose prose-sm max-w-none ${isStreaming ? 'streaming-token' : ''}" data-content="${msg.id}">
          ${escapeHtml(msg.content)}
        </div>
        ${reply ? `
          <div class="reply-container mt-3 pt-3 border-t border-well/30" data-reply-id="${reply.id}">
            <header class="flex items-baseline justify-between gap-2 mb-2">
              <time class="text-fog/60 text-xs font-medium" datetime="${escapeHtml(reply.created_at)}">${formatTime(reply.created_at)}</time>
              <div class="flex items-center gap-1">
                <button type="button" class="edit-btn p-1.5 rounded-lg hover:bg-well/50 transition-colors text-fog/50 hover:text-patina" aria-label="Edit reply" title="Edit" data-reply-id="${reply.id}">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
                </button>
                <button type="button" class="delete-btn p-1.5 rounded-lg hover:bg-well/50 transition-colors text-fog/50 hover:text-ember" aria-label="Delete reply" title="Delete" data-reply-id="${reply.id}">
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
                </button>
              </div>
            </header>
            <div class="message-content prose prose-sm max-w-none text-fog/90" style="font-style: italic; border-left: 2px solid var(--color-patina); padding-left: 0.75rem; margin-left: 0.5rem;">
              ${escapeHtml(reply.content)}
            </div>
          </div>
        ` : ''}
      </article>
    `;

    // Add event listeners
    if (isUser) {
      const retryBtn = wrapper.querySelector('.retry-single-btn');
      if (retryBtn) retryBtn.addEventListener('click', () => handleRetry(msg.id));
    }

    const editBtn = wrapper.querySelector('.edit-btn');
    if (editBtn) {
      const replyId = editBtn.dataset.replyId;
      editBtn.addEventListener('click', () => openEditModal(replyId ? parseInt(replyId) : msg.id));
    }

    const deleteBtn = wrapper.querySelector('.delete-btn');
    if (deleteBtn) {
      const replyId = deleteBtn.dataset.replyId;
      deleteBtn.addEventListener('click', () => openDeleteModal(replyId ? parseInt(replyId) : msg.id));
    }

    return wrapper;
  }

  function escapeHtml(text) {
    // Escapes &, <, > and quotes, so it is safe for both element text and attribute contexts
    return String(text)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function renderMessages(messages, append = false) {
    if (!append) {
      els.entriesList.innerHTML = '';
      state.hiddenCount = 0;
    }

    if (messages.length === 0 && !append) {
      showEmptyState();
      return;
    }

    hideEmptyState();

    // Group by date
    const groups = new Map();
    messages.forEach(msg => {
      const dateKey = formatDateGroup(msg.created_at);
      if (!groups.has(dateKey)) groups.set(dateKey, []);
      groups.get(dateKey).push(msg);
    });

    let first = true;
    for (const [dateLabel, groupMessages] of groups) {
      if (!first || append) {
        // Check if date tab already exists
        const existingTab = els.entriesList.querySelector(`.date-tab[data-date="${dateLabel}"]`);
        if (!existingTab) {
          els.entriesList.appendChild(createDateTab(dateLabel));
        }
      } else {
        first = false;
      }

      groupMessages.forEach(msg => {
        // Only render user messages (replies are nested)
        if (msg.role === 'user') {
          const el = createMessageElement(msg);
          els.entriesList.appendChild(el);
        }
      });
    }

    // Update load more button
    els.loadMoreContainer.classList.toggle('hidden', !state.hasMore);
  }

  function appendStreamingToken(messageId, token) {
    const contentEl = document.querySelector(`[data-content="${messageId}"]`);
    if (contentEl) {
      contentEl.textContent += token;
      contentEl.classList.add('streaming-token');
      // Auto-scroll to bottom
      contentEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  function finalizeStreaming(messageId) {
    const contentEl = document.querySelector(`[data-content="${messageId}"]`);
    if (contentEl) {
      contentEl.classList.remove('streaming-token');
      contentEl.classList.add('streaming-done');
    }
    const article = document.querySelector(`[data-message-id="${messageId}"]`);
    if (article) article.classList.remove('streaming');
  }

  function showEmptyState() {
    els.emptyState.classList.remove('hidden');
    els.entriesContainer.classList.add('hidden');
  }

  function hideEmptyState() {
    els.emptyState.classList.add('hidden');
    els.entriesContainer.classList.remove('hidden');
  }

  // ==================== Data Loading ====================
  async function loadMessages(append = false) {
    if (state.loading || (!state.hasMore && append)) return;
    state.loading = true;

    try {
      const params = {
        limit: state.pageSize,
        offset: append ? state.messages.length : 0,
      };
      if (state.searchQuery) params.q = state.searchQuery;

      const newMessages = await api.messages.list(params);

      if (append) {
        state.messages.push(...newMessages);
      } else {
        state.messages = newMessages;
      }

      state.hasMore = newMessages.length === state.pageSize;
      renderMessages(newMessages, append);
    } catch (err) {
      console.error('Failed to load messages:', err);
      showToast('Failed to load entries');
    } finally {
      state.loading = false;
    }
  }

  async function loadThemes() {
    try {
      const themes = await api.themes.list();
      renderThemes(themes);
    } catch (err) {
      console.error('Failed to load themes:', err);
      els.themesLoading.textContent = 'Unable to load';
    }
  }

  // ==================== Actions ====================
  async function handleSubmit(e) {
    e.preventDefault();
    const content = state.draft.trim();
    if (!content) return;

    const submitBtn = els.submitBtn;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<svg class="w-5 h-5 mr-2 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg> Saving...';

    try {
      // Save user message
      const userMsg = await api.messages.create({ role: 'user', content });

      // Add to state and render immediately
      state.messages.unshift(userMsg);
      renderMessages([userMsg]);
      hideEmptyState();

      // Clear composer
      clearComposer();

      // Stream AI reply
      await streamReply(userMsg.id);
    } catch (err) {
      console.error('Failed to save entry:', err);
      showToast('Failed to save entry');
    } finally {
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"/></svg> Save';
    }
  }

  async function streamReply(userMessageId) {
    state.streamingId = userMessageId;
    const submitBtn = els.submitBtn;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<svg class="w-5 h-5 mr-2 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg> Listening...';

    try {
      await api.messages.stream(userMessageId,
        (chunk) => {
          appendStreamingToken(userMessageId, chunk);
        },
        () => {
          finalizeStreaming(userMessageId);
          // Reload to get the saved reply with proper ID
          loadMessages(false);
        },
        (err) => {
          console.error('Stream error:', err);
          showToast('Failed to get reply');
          finalizeStreaming(userMessageId);
        }
      );
    } finally {
      state.streamingId = null;
      submitBtn.disabled = false;
      submitBtn.innerHTML = '<svg class="w-5 h-5 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"/></svg> Save';
    }
  }

  async function handleRetry(messageId) {
    const btn = document.querySelector(`[data-id="${messageId}"] .retry-single-btn`);
    if (btn) {
      btn.disabled = true;
      btn.innerHTML = '<svg class="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>';
    }

    try {
      await streamReply(messageId);
    } catch (err) {
      console.error('Retry failed:', err);
      showToast('Failed to retry');
    } finally {
      if (btn) {
        btn.disabled = false;
        btn.innerHTML = '<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>';
      }
    }
  }

  async function handleEdit(messageId, newContent) {
    try {
      const updated = await api.messages.update(messageId, { content: newContent });
      // Update in state
      const idx = state.messages.findIndex(m => m.id === messageId);
      if (idx !== -1) state.messages[idx] = updated;
      // Re-render
      loadMessages(false);
      showToast('Entry updated');
    } catch (err) {
      console.error('Edit failed:', err);
      showToast('Failed to update entry');
    }
  }

  async function handleDelete(messageId) {
    try {
      await api.messages.delete(messageId);
      state.messages = state.messages.filter(m => m.id !== messageId);
      loadMessages(false);
      showToast('Entry deleted');
    } catch (err) {
      console.error('Delete failed:', err);
      showToast('Failed to delete entry');
    }
  }

  async function handleLoadMore() {
    await loadMessages(true);
  }

  function clearComposer() {
    els.composerInput.value = '';
    state.draft = '';
    updateCharCount();
    clearDraft();
    els.composerInput.style.height = 'auto';
    els.composerInput.style.height = els.composerInput.scrollHeight + 'px';
  }

  // ==================== Modals ====================
  function openEditModal(messageId) {
    const msg = state.messages.find(m => m.id === messageId);
    if (!msg) return;

    state.editingId = messageId;
    els.editInput.value = msg.content;
    els.editModal.showModal();
    els.editInput.focus();
    els.editInput.setSelectionRange(msg.content.length, msg.content.length);
  }

  function closeEditModal() {
    state.editingId = null;
    els.editInput.value = '';
    els.editModal.close();
  }

  function openDeleteModal(messageId) {
    state.deletingId = messageId;
    els.deleteModal.showModal();
  }

  function closeDeleteModal() {
    state.deletingId = null;
    els.deleteModal.close();
  }

  // ==================== Search ====================
  function handleSearch(query) {
    state.searchQuery = query.trim();
    state.page = 0;
    loadMessages(false);
  }

  // ==================== Toast ====================
  function showToast(message) {
    // Simple toast implementation
    const toast = document.createElement('div');
    toast.className = 'fixed bottom-20 left-1/2 -translate-x-1/2 glass-pane px-4 py-2 rounded-lg text-sm z-50 animate-fade-in';
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transition = 'opacity 0.3s';
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  // ==================== Event Listeners ====================
  function initEventListeners() {
    // Composer
    els.composerForm.addEventListener('submit', handleSubmit);
    els.composerInput.addEventListener('input', (e) => {
      state.draft = e.target.value;
      updateCharCount();
      saveDraft();
      // Auto-resize
      e.target.style.height = 'auto';
      e.target.style.height = e.target.scrollHeight + 'px';
    });

    // Retry button (for last entry without reply)
    els.retryBtn.addEventListener('click', () => {
      const lastUserMsg = state.messages.find(m => m.role === 'user');
      if (lastUserMsg) handleRetry(lastUserMsg.id);
    });

    // Load more
    els.loadMoreBtn.addEventListener('click', handleLoadMore);

    // Theme toggle
    els.themeToggle.addEventListener('click', toggleTheme);

    // Starters
    els.starterBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        const starter = btn.dataset.starter;
        els.composerInput.value = starter;
        state.draft = starter;
        updateCharCount();
        saveDraft();
        els.composerInput.focus();
        els.composerInput.style.height = 'auto';
        els.composerInput.style.height = els.composerInput.scrollHeight + 'px';
      });
    });

    // Edit modal
    els.editForm.addEventListener('submit', (e) => {
      e.preventDefault();
      if (state.editingId) {
        handleEdit(state.editingId, els.editInput.value.trim());
        closeEditModal();
      }
    });
    els.editCancel.addEventListener('click', closeEditModal);
    els.editModal.addEventListener('click', (e) => {
      if (e.target === els.editModal) closeEditModal();
    });

    // Delete modal
    els.deleteConfirm.addEventListener('click', () => {
      if (state.deletingId) {
        handleDelete(state.deletingId);
        closeDeleteModal();
      }
    });
    els.deleteCancel.addEventListener('click', closeDeleteModal);
    els.deleteModal.addEventListener('click', (e) => {
      if (e.target === els.deleteModal) closeDeleteModal();
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      // Ctrl/Cmd + Enter to submit
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !e.shiftKey) {
        if (document.activeElement === els.composerInput) {
          e.preventDefault();
          els.composerForm.dispatchEvent(new Event('submit'));
        }
      }
      // Escape to close modals
      if (e.key === 'Escape') {
        if (els.editModal.open) closeEditModal();
        if (els.deleteModal.open) closeDeleteModal();
      }
    });

    // Search (if search input exists on page)
    const searchInput = document.getElementById('search-input');
    if (searchInput) {
      let searchDebounce;
      searchInput.addEventListener('input', (e) => {
        clearTimeout(searchDebounce);
        searchDebounce = setTimeout(() => handleSearch(e.target.value), 300);
      });
    }
  }

  // ==================== Initialization ====================
  async function init() {
    initTheme();
    loadDraft();
    initEventListeners();
    await Promise.all([loadMessages(false), loadThemes()]);

    // Check for health
    try {
      const health = await api.health();
      if (health.ollama !== 'connected') {
        showToast('Ollama not connected. Start with: ollama serve');
      }
    } catch (e) {
      console.warn('Health check failed:', e);
    }
  }

  // Start when DOM ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();