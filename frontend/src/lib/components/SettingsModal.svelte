<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import {
    modelsStore,
    availableModelsStore,
    currentModelStore,
    modelsLoadingStore,
    pullingModelStore,
    pullProgressStore,
    pullErrorStore,
    loadSettings,
    loadModels,
    saveSettings,
    pullModel,
    formatModelName,
    formatModelSize,
  } from '$lib/stores/settings.js';

  export let open = false;

  const dispatch = createEventDispatcher<{ close: void }>();

  let pullName = '';

  function handleOverlayClick(event: MouseEvent) {
    if (event.target === event.currentTarget) {
      close();
    }
  }

  function handleOverlayKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape') {
      close();
    }
  }

  let loaded = false;

  async function handleOpen() {
    if (loaded) return;
    loaded = true;
    await Promise.all([loadSettings(), loadModels()]);
  }

  onMount(() => {
    if (open) handleOpen();
  });

  $: if (open) handleOpen();

  function close() {
    dispatch('close');
  }

  async function handleModelChange(modelName: string) {
    await saveSettings({ ollama_model: modelName });
  }

  async function handlePullModel(modelName: string) {
    const name = modelName.trim();
    if (!name) return;
    try {
      await pullModel(name);
      pullName = '';
      await saveSettings({ ollama_model: name });
    } catch (err) {
      console.error('Pull failed:', err);
    }
  }

  function getModelDescription(model: { name: string; details: Record<string, unknown> | null }) {
    if (!model.details) return '';
    const details = model.details as Record<string, unknown>;
    const parts: string[] = [];
    if (details.parameter_size) parts.push(`${details.parameter_size} params`);
    if (details.quantization_level) parts.push(details.quantization_level as string);
    if (details.family) parts.push(details.family as string);
    return parts.join(' • ');
  }
</script>

{#if open}
<div class="modal-overlay paper-layer-float max-w-2xl w-full mx-auto rounded-2xl p-0" on:click={handleOverlayClick} on:keydown={handleOverlayKeydown} role="dialog" aria-modal="true" aria-labelledby="settings-title" tabindex="-1">
  <div class="modal-container">
    <!-- Header -->
    <header class="modal-header flex items-center justify-between px-6 py-4 border-b border-subtle">
      <h2 id="settings-title" class="font-display text-xl font-medium text-primary">Settings</h2>
      <button type="button" class="btn-ghost p-2" on:click={close} aria-label="Close settings">
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M6 18L18 6M6 6l12 12"/>
        </svg>
      </button>
    </header>

    <!-- Content -->
    <div class="modal-content flex-1 overflow-y-auto p-6">
      <div class="modal-tabs flex gap-2 mb-6 border-b border-subtle pb-2" role="tablist" aria-label="Settings categories">
        <button
          role="tab"
          aria-selected={true}
          class="modal-tab font-ui text-sm font-medium px-3 py-2 rounded-lg transition-colors"
          id="tab-models"
          aria-controls="panel-models"
        >
          Models
        </button>
      </div>

      <div class="modal-panel" role="tabpanel" aria-labelledby="tab-models">
        <!-- Current Model -->
        <div class="current-model-section mb-6 p-4">
          <label class="block font-ui text-xs font-semibold tracking-[0.02em] text-secondary mb-2" for="current-model-badge">Current Model</label>
          <div class="current-model-badge flex items-center gap-2" id="current-model-badge">
            {#if $currentModelStore}
              <span class="font-mono text-sm text-primary">{formatModelName($currentModelStore)}</span>
              {#if $availableModelsStore.some(m => m.name === $currentModelStore)}
                <span class="theme-pill text-xs">Pulled</span>
              {/if}
            {/if}
          </div>
        </div>

        <!-- Models Ollama already has locally -->
        {#if $availableModelsStore.length > 0}
        <section class="model-section mb-8">
          <h3 class="font-ui text-xs font-semibold tracking-[0.02em] text-secondary mb-4">Ready to Use</h3>
          <div class="model-grid grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {#each $availableModelsStore as model}
            <button
              type="button"
              class="model-card relative p-4 transition-all duration-200 text-left flex flex-col gap-2"
              on:click={() => handleModelChange(model.name)}
              aria-pressed={model.name === $currentModelStore}
            >
              <div class="model-card-header flex items-center justify-between gap-2">
                <span class="model-name font-ui font-medium text-sm text-primary">{formatModelName(model.name)}</span>
                <span class="theme-pill text-xs">Pulled</span>
              </div>
              <p class="model-desc text-xs text-secondary leading-relaxed">{getModelDescription(model)}</p>
              <p class="model-size font-mono text-xs text-muted">{formatModelSize(model.size)}</p>
              {#if model.name === $currentModelStore}
              <svg class="model-check absolute top-4 right-4 w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
              </svg>
              {/if}
            </button>
            {/each}
          </div>
        </section>
        {/if}

        <!-- Pull any model by name -->
        <section class="model-section">
          <h3 class="font-ui text-xs font-semibold tracking-[0.02em] text-secondary mb-3">Pull a Model</h3>
          <p class="text-xs text-muted mb-3">
            Type the model name from ollama.com/library, for example
            <code class="inline-code font-mono text-xs">llama3.2:3b</code>. It downloads to your machine.
          </p>
          <form class="pull-form flex gap-2 items-center" on:submit|preventDefault={() => handlePullModel(pullName)}>
            <input
              type="text"
              class="input-field flex-1 min-w-0 font-mono text-sm"
              placeholder="model:tag"
              aria-label="Model name to pull"
              bind:value={pullName}
              disabled={$pullingModelStore !== null}
            />
            <button
              type="submit"
              class="btn-primary flex-shrink-0 min-w-[5rem]"
              disabled={!pullName.trim() || $pullingModelStore !== null}
            >
              {#if $pullingModelStore}
                <span class="pull-progress flex items-center gap-2 text-sm">
                  <span class="spinner-sm w-4 h-4"></span>
                  <span>{$pullProgressStore}</span>
                </span>
              {:else}
                Pull
              {/if}
            </button>
          </form>
          {#if $pullErrorStore}
            <p class="text-xs mt-2 text-crisis" role="alert">{$pullErrorStore}</p>
          {/if}
        </section>

        {#if $modelsStore.length === 0 && !$modelsLoadingStore}
        <div class="empty-state text-center py-8">
          <svg class="w-12 h-12 mx-auto text-muted mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.734-.988-2.386l-.548-.547z"/>
          </svg>
          <p class="text-secondary mb-3">No models found. Is Ollama running?</p>
          <button type="button" class="btn-primary" on:click={loadModels}>Refresh</button>
        </div>
        {/if}
      </div>
    </div>

    <!-- Footer -->
    <footer class="modal-footer flex justify-end px-6 py-4 border-t border-subtle">
      <button type="button" class="btn-secondary" on:click={close}>Done</button>
    </footer>
  </div>
</div>
{/if}

<style>
  .modal-overlay {
    position: fixed;
    inset: 0;
    background: var(--dialog-overlay-bg);
    backdrop-filter: blur(4px);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 100;
    animation: ink-appear 0.2s ease-out;
    padding: 1rem;
  }

  .modal-container {
    display: flex;
    flex-direction: column;
    max-height: var(--dialog-max-height);
    animation: page-turn-in 0.35s ease-out;
    overflow: hidden;
  }

  .modal-tab {
    color: var(--text-secondary);
    background: transparent;
    border: none;
  }

  .modal-tab:hover {
    color: var(--text-primary);
    background: var(--button-ghost-bg-hover);
  }

  .current-model-section {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: var(--card-radius);
  }

  .model-card {
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: var(--card-radius);
  }

  .model-card:hover {
    border-color: var(--accent-primary);
    background: var(--accent-wash);
  }

  .model-card:focus-visible {
    outline: var(--focus-width) solid var(--accent-primary);
    outline-offset: var(--focus-offset);
  }

  .model-check {
    color: var(--accent-primary);
  }

  .inline-code {
    background: var(--card-bg-elevated);
    padding: 0.125rem 0.375rem;
    border-radius: var(--radius-sm);
  }

  .spinner-sm {
    border: 2px solid transparent;
    border-top-color: currentColor;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }

  @keyframes spin {
    to { transform: rotate(360deg); }
  }

  /* Reduced motion */
  @media (prefers-reduced-motion: reduce) {
    .modal-overlay, .modal-container, .model-card { animation: none !important; transition: none !important; }
  }
</style>