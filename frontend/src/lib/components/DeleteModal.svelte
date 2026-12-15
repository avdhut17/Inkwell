<script lang="ts">
  import { onMount } from 'svelte';
  import { deleteMessage } from '$lib/stores/journal.js';

  export let messageId: number;
  export let onClose: () => void;

  let dialogRef: HTMLDialogElement;

  async function handleConfirm() {
    await deleteMessage(messageId);
    onClose();
  }

  function handleCancel() {
    onClose();
  }

  // Open modal on mount
  onMount(() => {
    dialogRef?.showModal();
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
  class="paper-layer-float max-w-sm w-full mx-auto rounded-2xl p-6"
  aria-modal="true"
  aria-labelledby="delete-modal-title"
  on:close={handleClose}
>
  <h3 id="delete-modal-title" class="font-display text-lg font-medium mb-2">Delete entry?</h3>
  <p class="text-secondary text-sm mb-4">This will also delete any reply. This cannot be undone.</p>
  <div class="flex justify-end gap-2">
    <button type="button" class="btn-secondary" on:click={handleCancel}>Cancel</button>
    <button type="button" class="btn-danger" on:click={handleConfirm}>Delete</button>
  </div>
</dialog>