<script lang="ts">
  import { onMount } from 'svelte';
  import { updateMessage } from '$lib/stores/journal.js';

  export let messageId: number;
  export let content: string;
  export let onClose: () => void;

  let localContent = content;
  let dialogRef: HTMLDialogElement;
  let textareaRef: HTMLTextAreaElement;

  async function handleSubmit(e: Event) {
    e.preventDefault();
    const trimmed = localContent.trim();
    if (!trimmed) return;

    await updateMessage(messageId, trimmed);
    onClose();
  }

  function handleCancel() {
    onClose();
  }

  // Open modal and focus on mount
  onMount(() => {
    dialogRef?.showModal();
    textareaRef?.focus();
    textareaRef?.setSelectionRange(localContent.length, localContent.length);
  });

  // Close handler for Esc key / backdrop click
  function handleClose(e: Event) {
    if (e.target === dialogRef || (e as KeyboardEvent).key === 'Escape') {
      onClose();
    }
  }
</script>

<dialog
  bind:this={dialogRef}
  class="paper-layer-float max-w-md w-full mx-auto rounded-2xl p-6"
  aria-modal="true"
  aria-labelledby="edit-modal-title"
  on:close={handleClose}
>
  <form on:submit={handleSubmit} id="edit-form">
    <h3 id="edit-modal-title" class="font-display text-lg font-medium mb-4">Edit entry</h3>
    <textarea
      bind:this={textareaRef}
      bind:value={localContent}
      name="content"
      rows="6"
      class="input-field w-full font-display"
      required
    ></textarea>
    <div class="flex justify-end gap-2 mt-4">
      <button type="button" class="btn-secondary" on:click={handleCancel}>Cancel</button>
      <button type="submit" class="btn-primary">Save changes</button>
    </div>
  </form>
</dialog>