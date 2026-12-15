<script lang="ts">
  import { goto } from '$app/navigation';

  const starters = [
    "What's been on your mind lately?",
    "Describe a moment this week that felt meaningful.",
    "What's something you're carrying right now?",
    "If today had a color, what would it be?",
    "What would you tell yourself a year ago?",
    "What's a question you've been avoiding?",
  ];

  function useStarter(starter: string) {
    localStorage.setItem('inkwell_starter', starter);
    goto('/journal');
  }
</script>

<main class="min-h-screen flex flex-col">
  <!-- Header -->
  <header class="border-b border-subtle px-4 md:px-6 py-4 flex items-center justify-between">
    <a href="/journal" class="flex items-center gap-3" aria-label="InkWell Home">
      <img src="/logos/inkwell-symbol.png" alt="InkWell" class="w-6 h-6 logo-symbol-light" />
      <img src="/logos/inkwell-symbol-dark.png" alt="InkWell" class="w-6 h-6 logo-symbol-dark" />
      <span class="font-display text-xl font-medium">InkWell</span>
    </a>
    <nav class="flex items-center gap-4">
      <a href="/journal" class="btn-primary">Begin Writing</a>
    </nav>
  </header>

  <!-- Hero -->
  <section class="flex-1 flex items-center justify-center px-4 md:px-6 py-12 md:py-16">
    <div class="max-w-3xl w-full text-center">
      <h1 class="font-display text-4xl md:text-5xl lg:text-6xl font-light tracking-tight mb-6 animate-page-turn delay-1 leading-tight">
        A quiet place for your thoughts.
      </h1>
      <p class="text-secondary text-lg md:text-xl mb-10 max-w-2xl mx-auto leading-relaxed animate-page-turn delay-2">
        No accounts. No cloud. No AI training on your data. Just you, your words, and a gentle reflection from a local model running on your machine.
      </p>

      <!-- Starters -->
      <div class="space-y-3 mb-12 animate-page-turn delay-3">
        <p class="text-accent text-xs font-medium">Try starting with:</p>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 max-w-2xl mx-auto" id="starters">
          {#each starters as starter}
          <button
            type="button"
            class="starter-btn"
            on:click={() => useStarter(starter)}
            aria-label="Start with: {starter}"
          >
            {starter}
          </button>
          {/each}
        </div>
      </div>

      <!-- Features -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4 md:gap-6 text-left max-w-2xl mx-auto animate-page-turn delay-4">
        <div class="paper-layer-elevated p-6 rounded-2xl">
          <svg class="w-6 h-6 text-accent mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
          </svg>
          <h2 class="font-display text-lg font-medium mb-1">Truly Private</h2>
          <p class="text-secondary text-sm">SQLite database in your LOCALAPPDATA. Zero network calls except to local Ollama.</p>
        </div>
        <div class="paper-layer-elevated p-6 rounded-2xl">
          <svg class="w-6 h-6 text-accent mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.734-.988-2.386l-.548-.547z"/>
          </svg>
          <h2 class="font-display text-lg font-medium mb-1">Local AI</h2>
          <p class="text-secondary text-sm">Runs via Ollama. Supports any model. Your words never leave your machine.</p>
        </div>
        <div class="paper-layer-elevated p-6 rounded-2xl">
          <svg class="w-6 h-6 text-accent mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/>
          </svg>
          <h2 class="font-display text-lg font-medium mb-1">Export Anytime</h2>
          <p class="text-secondary text-sm">Markdown export with one click. No lock-in, no subscription.</p>
        </div>
      </div>
    </div>
  </section>

  <!-- Footer -->
  <footer class="border-t border-subtle px-4 md:px-6 py-6">
    <div class="max-w-4xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4 text-sm text-secondary">
      <p>InkWell — A companion, not a therapist. It can be wrong.</p>
      <div class="flex items-center gap-4">
        <a href="https://ollama.ai" target="_blank" rel="noopener" class="hover:text-accent transition-colors">Ollama</a>
      </div>
    </div>
    <!-- Crisis resources -->
    <div class="max-w-4xl mx-auto mt-4 pt-4 border-t border-subtle text-xs text-muted">
      <p><strong>If you need help (India):</strong> KIRAN 1800-599-0019 (24/7) • iCall +91 9152987821 • Vandrevala Foundation +91 9999666555 • <a href="https://findahelpline.com" target="_blank" rel="noopener" class="underline hover:text-accent">findahelpline.com</a></p>
    </div>
  </footer>
</main>