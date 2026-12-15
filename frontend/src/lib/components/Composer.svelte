<script lang="ts">
  import { draftStore, streamingStore, lastUserMessageStore, saveDraft, clearComposer, retryReply, createMessage, autosaveStore, errorStore } from '$lib/stores/journal.js';

  let textareaRef: HTMLTextAreaElement;

  async function handleSubmit(e: Event) {
    e.preventDefault();
    const content = $draftStore.trim();
    if (!content) return;

    // Clear any previous error
    errorStore.set(null);

    try {
      // Save user message
      const userMsg = await createMessage('user', content);

      // Clear composer
      clearComposer();

      // Stream AI reply
      await retryReply(userMsg.id);
    } catch (err) {
      // Surface the error so the user isn't left wondering what happened
      const message = err instanceof Error ? err.message : 'Failed to save entry. Please try again.';
      errorStore.set(message);
      console.error('Failed to save entry:', err);
    }
  }

  function handleInput(e: Event) {
    const target = e.target as HTMLTextAreaElement;
    saveDraft(target.value);
    // Auto-resize
    target.style.height = 'auto';
    target.style.height = `${target.scrollHeight}px`;
  }


</script>

<form on:submit={handleSubmit} class="max-w-3xl mx-auto px-4 md:px-6 py-4" novalidate>
  <div class="flex flex-col gap-3">
    <div class="relative">
      <textarea
        bind:this={textareaRef}
        id="composer-input"
        name="content"
        rows="3"
        placeholder="What's on your mind?"
        class="composer-textarea input-field w-full"
        aria-label="Journal entry"
        required
        maxlength="12000"
        on:input={handleInput}
        value={$draftStore}
      ></textarea>
      <div class="absolute bottom-2 right-2 flex items-center gap-1 text-xs text-muted" aria-hidden="true">
        <span>{$draftStore.length}</span>
        <span>/12000</span>
      </div>
    </div>

    <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
      <div class="flex items-center gap-3">
        <label class="flex items-center gap-2 cursor-pointer">
          <input type="checkbox" bind:checked={$autosaveStore} class="sr-only peer" />
          <span class="text-secondary text-sm peer-checked:text-accent">Auto-save draft</span>
        </label>
        {#if $draftStore.trim()}
        <span class="text-muted text-xs" aria-live="polite">Draft saved</span>
        {/if}
      </div>

      <div class="flex items-center gap-2">
        <button
          type="submit"
          class="btn-primary px-6 py-3"
          disabled={!$draftStore.trim() || $streamingStore !== null}
          aria-label="Save entry"
        >
          {#if $streamingStore}
          <svg class="w-4 h-4 mr-2 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
          Listening...
          {:else}
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"/></svg>
          Save
          {/if}
        </button>

        {#if $lastUserMessageStore && !$streamingStore}
        <button
          type="button"
          class="btn-secondary px-6 py-3"
          on:click={() => retryReply($lastUserMessageStore!.id)}
          aria-label="Ask for a reply"
        >
          <svg class="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
          Ask for a reply
        </button>
        {/if}
      </div>
    </div>
  </div>
</form>