<script lang="ts">
  // Crisis resources component - always visible
</script>

<!-- Reserve space to prevent CLS: ~120px collapsed, ~200px expanded -->
<div class="max-w-xs mx-auto mb-6" aria-live="polite" style="min-height: 80px;">
  <details class="paper-layer-elevated rounded-xl p-3 border border-subtle" id="crisis-details">
    <summary class="flex items-center gap-2 cursor-pointer text-secondary text-sm font-medium select-none list-none" aria-expanded="false" aria-controls="crisis-content">
      <svg class="w-4 h-4 text-crisis flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true" width="16" height="16">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/>
      </svg>
      If you need help
    </summary>
    <div id="crisis-content" class="mt-3 space-y-2 text-xs text-muted" role="region" aria-label="Crisis helpline numbers">
      <p><strong>1800-599-0019</strong> — KIRAN Mental Health Helpline (Govt. of India, 24/7)</p>
      <p><strong>+91 9152987821</strong> — iCall (TISS, 9am–11pm)</p>
      <p><strong>+91 9999666555</strong> — Vandrevala Foundation (24/7)</p>
      <p><strong>+91 9820466726</strong> — AASRA (24/7)</p>
      <p><a href="https://findahelpline.com" target="_blank" rel="noopener" class="underline hover:text-accent">More helplines</a></p>
    </div>
  </details>
</div>