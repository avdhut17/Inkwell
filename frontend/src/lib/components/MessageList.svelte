<script lang="ts">
  import { messagesStore, userMessagesStore, formatDateGroup, formatTime, type Message, retryReply, openEdit, openDelete, streamingStore, submitFeedback, getFeedback } from '$lib/stores/journal.js';
  // Helper functions available in template
  function getReplies(messageId: number) {
    return $messagesStore.filter(m => m.reply_to_id === messageId && m.role === 'assistant');
  }

  function getDateGroups() {
    const groups = new Map<string, Message[]>();
    $userMessagesStore.forEach(msg => {
      const dateKey = formatDateGroup(msg.created_at);
      if (!groups.has(dateKey)) groups.set(dateKey, []);
      groups.get(dateKey)!.push(msg);
    });
    return Array.from(groups.entries());
  }

  function isStreaming(reply: Message): boolean {
    return reply.id === -1 && $streamingStore === reply.reply_to_id;
  }
</script>

{#if $messagesStore.length > 0}
<div id="entries-list" class="space-y-8">
  {#each getDateGroups() as [dateLabel, groupMessages], groupIndex}
    {#if groupIndex > 0}
    <div class="date-tab" data-date={dateLabel}>{dateLabel}</div>
    {/if}
    {#each groupMessages as msg}
    <div class="entry-item" data-id={msg.id} data-role={msg.role}>
      <article class="message-user" data-message-id={msg.id}>
        <header class="flex items-baseline justify-between gap-2 mb-2">
          <time class="text-muted text-xs font-medium" datetime={msg.created_at}>{formatTime(msg.created_at)}</time>
          <div class="flex items-center gap-1">
            {#if getReplies(msg.id).length === 0 && !$streamingStore}
            <button
              type="button"
              class="btn-ghost p-3 min-h-[44px] min-w-[44px]"
              on:click={() => retryReply(msg.id)}
              aria-label="Ask for a reply"
              title="Ask for a reply"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/></svg>
            </button>
            {/if}
            <button
              type="button"
              class="btn-ghost p-3 min-h-[44px] min-w-[44px]"
              on:click={() => openEdit(msg.id)}
              aria-label="Edit entry"
              title="Edit"
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
            </button>
            <button
              type="button"
              class="btn-ghost p-3 min-h-[44px] min-w-[44px]"
              on:click={() => openDelete(msg.id)}
              aria-label="Delete entry"
              title="Delete"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
            </button>
          </div>
        </header>
        <div class="message-content prose prose-sm max-w-none whitespace-pre-wrap" data-content={msg.id}>
          {msg.content}
        </div>

        {#each getReplies(msg.id) as reply}
        <div class="reply-container" data-reply-id={reply.id}>
          <header class="flex items-baseline justify-between gap-2 mb-2">
            <time class="text-muted text-xs font-medium" datetime={reply.created_at}>{formatTime(reply.created_at)}</time>
            <div class="flex items-center gap-1">
              <button
                type="button"
                class="btn-ghost p-3 min-h-[44px] min-w-[44px]"
                on:click={() => openEdit(reply.id)}
                aria-label="Edit reply"
                title="Edit"
                disabled={isStreaming(reply)}
              >
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"/></svg>
              </button>
              <button
                type="button"
                class="btn-ghost p-3 min-h-[44px] min-w-[44px]"
                on:click={() => openDelete(reply.id)}
                aria-label="Delete reply"
                title="Delete"
                disabled={isStreaming(reply)}
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"/></svg>
              </button>
            </div>
          </header>
          <div class="message-content prose prose-sm max-w-none whitespace-pre-wrap reply-content" 
               aria-live={isStreaming(reply) ? 'polite' : 'off'}
               aria-atomic="true"
               class:streaming={isStreaming(reply)}>
            {reply.content}
            {#if isStreaming(reply)}
            <span class="streaming-token" aria-hidden="true"></span>
            {/if}
          </div>
          <p class="text-xs text-muted mt-1 ml-6 font-ui">Reflection from a local model. It can be wrong.</p>
          <div class="flex items-center gap-2 mt-2 ml-6">
            <button
              type="button"
              class="btn-ghost p-2 min-h-[40px] min-w-[40px] text-sm"
              on:click={() => submitFeedback(reply.id, true)}
              aria-label="This reflection was helpful"
              title="Helpful"
              class:active={getFeedback(reply.id) === true}
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M14 10h4.764a2 2 0 011.789 2.894l-3.5 7A2 2 0 0115.263 21h-4.017c-.163 0-.326-.02-.485-.06L7 20m7-10V5a2 2 0 00-2-2h-.095c-.5 0-.905.405-.905.905 0 .714-.211 1.412-.608 2.006L7 11v9m7-10h-2M7 20H5a2 2 0 01-2-2v-6a2 2 0 012-2h2.5"/></svg>
            </button>
            <button
              type="button"
              class="btn-ghost p-2 min-h-[40px] min-w-[40px] text-sm"
              on:click={() => submitFeedback(reply.id, false)}
              aria-label="This reflection was not helpful"
              title="Not helpful"
              class:active={getFeedback(reply.id) === false}
            >
              <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M10 14h4.764a2 2 0 001.789-2.894l3.5-7A2 2 0 0015.263 3h-4.017c-.163 0-.326-.02-.485-.06L7 4m7 10v15a2 2 0 01-2 2h-.095c-.5 0-.905-.405-.905-.905 0-.714.211-1.412.608-2.006L7 13V4m7 10h2M7 4H5a2 2 0 00-2 2v6a2 2 0 002 2h2.5"/></svg>
            </button>
          </div>
        </div>
        {/each}
      </article>
    </div>
    {/each}
  {/each}
</div>
{/if}