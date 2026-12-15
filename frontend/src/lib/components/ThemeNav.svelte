<script lang="ts">
  import { themesStore } from '$lib/stores/journal.js';
</script>

<nav id="themes-nav" class="flex flex-wrap gap-2 min-h-[24px]" aria-label="Recurring themes">
  {#if $themesStore.length > 0}
  <span class="text-muted text-xs self-center mr-2">Recurring threads:</span>
  {/if}
  {#if $themesStore.length === 0}
  <span class="text-muted text-sm">No recurring threads yet</span>
  {:else}
  {#each $themesStore as theme}
  <span class="theme-pill">{theme.label} ({theme.count})</span>
  {/each}
  {/if}
</nav>