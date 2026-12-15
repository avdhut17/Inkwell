<script lang="ts">
  import { onMount } from 'svelte';
  import { browser } from '$app/env';
  import MessageList from '$lib/components/MessageList.svelte';
  import Composer from '$lib/components/Composer.svelte';
  import ThemeNav from '$lib/components/ThemeNav.svelte';
  import CrisisResources from '$lib/components/CrisisResources.svelte';
  import EditModal from '$lib/components/EditModal.svelte';
  import DeleteModal from '$lib/components/DeleteModal.svelte';
  import SettingsModal from '$lib/components/SettingsModal.svelte';
  import {
    messagesStore,
    draftStore,
    editingStore,
    deletingStore,
    streamingStore,
    loadingStore,
    errorStore,
    hasMoreStore,
    searchStore,
    themesStore,
    setSearch,
    loadMessages,
    loadThemes,
    toggleTheme,
    themeStore,
    initTheme
  } from '$lib/stores/journal.js';

  let settingsOpen = false;

  // Data from server-side load function
  export let data: {
    messages: Array<{ id: number; role: 'user' | 'assistant'; content: string; created_at: string; reply_to_id: number | null }>;
    themes: Array<{ keyword: string; count: number; label: string }>;
    search: string;
    backendDown: boolean;
  };

  const starters = [
    "What's been on your mind lately?",
    "Describe a moment this week that felt meaningful.",
    "What's something you're carrying right now?",
    "If today had a color, what would it be?",
    "What would you tell yourself a year ago?",
    "What's a question you've been avoiding?",
  ];

  onMount(() => {
    if (browser) {
      initTheme();
      if (data.backendDown) {
        errorStore.set('Can\u2019t reach the local backend. Start it (port 5000), then retry.');
      }
      // Hydrate stores with SSR data
      messagesStore.set(data.messages);
      themesStore.set(data.themes);
      searchStore.set(data.search);
      // Check for starter from landing page
      const starter = localStorage.getItem('inkwell_starter');
      if (starter) {
        draftStore.set(starter);
        localStorage.removeItem('inkwell_starter');
      }
    }
  });

  async function loadMore() {
    await loadMessages(true);
  }
</script>

<div class="min-h-screen flex flex-col" id="app">
  <!-- Header -->
  <header class="border-b border-subtle px-4 md:px-6 py-3 flex flex-col md:flex-row items-start md:items-center justify-between gap-3">
    <div class="flex items-center gap-3">
      <a href="/journal" class="flex items-center gap-2" aria-label="InkWell Home">
        <img src="/logos/inkwell-symbol.png" alt="InkWell" class="w-6 h-6 logo-symbol-light" />
        <img src="/logos/inkwell-symbol-dark.png" alt="InkWell" class="w-6 h-6 logo-symbol-dark" />
        <span class="font-display text-xl font-medium">InkWell</span>
      </a>
      <span class="hidden sm:inline-flex items-center px-2 py-0.5 rounded-full bg-page-elevated text-muted text-xs font-medium border border-subtle">Local</span>
    </div>

    <div class="flex items-center gap-2">
      <button type="button" class="btn-ghost p-2" on:click={toggleTheme} aria-label="Toggle theme" aria-pressed={$themeStore === 'dark'}>
        {#if $themeStore === 'light'}
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/>
        </svg>
        {:else}
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"/>
        </svg>
        {/if}
      </button>
      <button type="button" class="btn-ghost p-2" on:click={() => settingsOpen = true} aria-label="Settings">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"/>
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"/>
        </svg>
      </button>
      <a href="/" class="btn-ghost p-2" aria-label="Back to landing">
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M10 19l-7-7m0 0l7-7m-7 7h18"/>
        </svg>
      </a>
    </div>
  </header>

  <!-- Main Journal Area -->
  <main class="flex-1 min-h-0 flex flex-col" id="journal-main">
    <!-- Fixed search/error area -->
    <div class="flex-shrink-0 px-4 md:px-6 py-4 border-b border-subtle bg-page/80 backdrop-blur-sm sticky top-0 z-10">
      <div class="max-w-3xl mx-auto space-y-4">
        <!-- Error banner -->
        {#if $errorStore}
        <div class="p-4 rounded-xl border border-crisis-border bg-crisis-wash text-crisis text-sm" role="alert" aria-live="assertive">
          <p class="font-medium">{$errorStore}</p>
          <button type="button" class="mt-2 text-accent underline hover:text-accent-hover" on:click={() => { errorStore.set(null); loadMessages(); }}>
            Try again
          </button>
        </div>
        {/if}

        <!-- Themes (moved here for better mobile visibility) -->
        {#if $themesStore.length > 0}
        <ThemeNav />
        {/if}

        <!-- Search -->
        <div>
          <label class="block text-xs font-ui font-medium text-secondary mb-1" for="search-input">Search entries</label>
          <div class="relative">
            <svg class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"/>
            </svg>
            <input
              id="search-input"
              type="search"
              class="input-field pl-10 pr-4"
              placeholder="Search your journal…"
              bind:value={$searchStore}
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Scrollable entries -->
    <div class="flex-1 overflow-auto px-4 md:px-6 py-6 pb-32">

    <!-- Loading state -->
    {#if $loadingStore && $messagesStore.length === 0}
    <section class="max-w-3xl mx-auto space-y-4 py-16" aria-label="Loading entries" aria-busy="true">
      <div class="skeleton h-20 rounded-xl mb-4"></div>
      <div class="skeleton h-20 rounded-xl mb-4"></div>
      <div class="skeleton h-20 rounded-xl mb-4"></div>
    </section>
    {:else if $messagesStore.length === 0 && !$streamingStore}
    <!-- Empty State -->
    <section id="empty-state" class="max-w-3xl mx-auto text-center py-16" aria-labelledby="empty-title">
      <svg class="empty-state-icon" viewBox="0 0 120 120" fill="none" aria-hidden="true">
        <rect x="10" y="10" width="100" height="100" rx="4" stroke="currentColor" stroke-width="2"/>
        <path d="M25 40h70M25 55h70M25 70h50M25 85h30" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
        <circle cx="95" cy="95" r="8" fill="currentColor"/>
      </svg>
      <h2 id="empty-title" class="font-display text-3xl md:text-4xl font-light tracking-tight mb-4 animate-page-turn delay-1">First page.</h2>
      <p class="text-secondary mb-8 max-w-md mx-auto leading-relaxed animate-page-turn delay-2">Start your journal. A local model will reflect back what it heard and ask one gentle question.</p>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 max-w-2xl mx-auto animate-page-turn delay-3" id="empty-starters">
        {#each starters as starter, idx}
        <button
          type="button"
          class="starter-btn"
          on:click={() => { draftStore.set(starter); document.getElementById('composer-input')?.focus(); }}
        >
          <span class="text-accent font-ui font-medium mr-3">{idx + 1}</span>
          <span>{starter}</span>
        </button>
        {/each}
      </div>
    </section>
    {:else}
    <section id="entries-container" class="max-w-3xl mx-auto" aria-label="Journal entries" aria-live="polite">
      <MessageList />
    </section>

    <!-- Load more -->
    {#if $hasMoreStore}
    <div class="max-w-3xl mx-auto mt-8 mb-4 text-center">
      <button type="button" class="btn-ghost" on:click={loadMore} aria-label="Load older entries">
        Load older entries
      </button>
    </div>
    {/if}
    {/if}
    </div>
  </main>

  <!-- Crisis resources -->
  <CrisisResources />

  <!-- Composer -->
  <footer class="border-t border-subtle bg-composer backdrop-blur-sm sticky bottom-0 z-10" id="composer-footer">
    <Composer />
  </footer>

  <!-- Edit Modal -->
  {#if $editingStore}
  <EditModal
    messageId={$editingStore}
    content={$messagesStore.find(m => m.id === $editingStore)?.content || ''}
    onClose={() => editingStore.set(null)}
  />
  {/if}

  <!-- Delete Modal -->
  {#if $deletingStore}
  <DeleteModal
    messageId={$deletingStore}
    onClose={() => deletingStore.set(null)}
  />
  {/if}

  <!-- Settings Modal -->
  <SettingsModal
    open={settingsOpen}
    on:close={() => settingsOpen = false}
  />
</div>