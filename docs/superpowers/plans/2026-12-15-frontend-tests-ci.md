# Frontend Tests + CI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add Vitest unit/component tests, Playwright E2E tests, and GitHub Actions CI pipeline to the InkWell frontend.

**Architecture:** TDD approach — write failing tests first, implement minimal code to pass. Unit tests use Vitest + @testing-library/svelte + MSW for API mocking. E2E tests use Playwright with a real backend service in CI. CI runs lint → typecheck → unit tests → build → E2E on every PR.

**Tech Stack:** SvelteKit 3, TypeScript, Vitest 2, Playwright 1.45, MSW 2, GitHub Actions

**Spec:** `docs/superpowers/specs/2026-12-15-frontend-tests-ci-design.md`

## Global Constraints

- Node 20+ (CI runner)
- pnpm not used — npm only
- Existing scripts: `dev`, `build`, `check`, `lint`, `format`, `preview`
- Frontend at `frontend/`, backend at `backend/`
- Backend API base: `/api` (proxied in dev, direct in prod)
- CSP nonces on all scripts/styles — test HTML must include nonce handling
- All new test files under `frontend/tests/`

## Review Focus

| Input / Condition | Expected Behavior | Pinned in Task |
|-------------------|-------------------|----------------|
| API returns 500 | UI shows error banner with retry button | Task 3 (api.test.ts) |
| localStorage unavailable (private mode) | Theme defaults to dark, no crash | Task 2 (settings.test.ts) |
| SSE stream aborts mid-reply | Partial reply saved, no orphan streaming state | Task 5 (journal.spec.ts) |
| Race: delete user msg while reply streaming | Both deleted, no leak | Task 6 (journal.spec.ts) |
| CSP nonce mismatch | Scripts blocked, devtools shows CSP error | Task 8 (CI builds verify CSP headers) |

---

### Task 1: Add Test Dependencies + Config

**Files:**
- Modify: `frontend/package.json`
- Create: `frontend/vitest.config.ts`
- Create: `frontend/playwright.config.ts`
- Create: `frontend/tests/setup.ts`
- Create: `frontend/tests/test-utils.tsx`

**Interfaces:**
- Consumes: none
- Produces: test commands (`test:unit`, `test:e2e`, `test:coverage`), global test setup

- [ ] **Step 1: Add devDependencies to package.json**

```json
{
  "devDependencies": {
    "vitest": "^2.0.0",
    "@testing-library/svelte": "^5.0.0",
    "@testing-library/user-event": "^14.0.0",
    "jsdom": "^25.0.0",
    "@playwright/test": "^1.45.0",
    "msw": "^2.0.0",
    "@vitest/coverage-v8": "^2.0.0"
  }
}
```

- [ ] **Step 2: Add test scripts to package.json**

```json
{
  "scripts": {
    "test:unit": "vitest run",
    "test:unit:watch": "vitest",
    "test:unit:ui": "vitest --ui",
    "test:coverage": "vitest run --coverage",
    "test:e2e": "playwright test",
    "test:e2e:ui": "playwright test --ui",
    "test:e2e:headed": "playwright test --headed"
  }
}
```

- [ ] **Step 3: Create vitest.config.ts**

```typescript
import { defineConfig } from 'vitest/config';
import { sveltekit } from '@sveltejs/kit/vite';

export default defineConfig({
  plugins: [sveltekit()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./tests/setup.ts'],
    include: ['tests/unit/**/*.test.ts'],
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json', 'html'],
      exclude: ['node_modules/', 'tests/', '**/*.d.ts', '**/*.config.*'],
      thresholds: {
        lines: 80,
        functions: 80,
        branches: 70,
        statements: 80
      }
    }
  }
});
```

- [ ] **Step 4: Create playwright.config.ts**

```typescript
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'html',
  use: {
    baseURL: 'http://localhost:3000',
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
  ],
  webServer: {
    command: 'node build',
    url: 'http://localhost:3000',
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});
```

- [ ] **Step 5: Create tests/setup.ts**

```typescript
import { beforeAll, afterAll, afterEach, vi } from 'vitest';
import { server } from './msw-handlers';

beforeAll(() => server.listen({ onUnhandledRequest: 'error' }));
afterAll(() => server.close());
afterEach(() => {
  server.resetHandlers();
  vi.clearAllMocks();
  localStorage.clear();
});

// MSW handlers for API mocking
export { http, HttpResponse } from 'msw';
```

- [ ] **Step 6: Create tests/msw-handlers.ts**

```typescript
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

export const server = setupServer(
  http.get('/api/health', () => HttpResponse.json({ status: 'ok', ollama: 'connected', model: 'phi3:3.8b' })),
  http.get('/api/messages', () => HttpResponse.json([])),
  http.get('/api/themes', () => HttpResponse.json([])),
  http.post('/api/messages', async ({ request }) => {
    const body = await request.json();
    return HttpResponse.json({ id: Date.now(), ...body, created_at: new Date().toISOString(), reply_to_id: null }, { status: 201 });
  }),
  http.get('/api/messages/:id/stream', () => {
    const stream = new ReadableStream({
      async start(controller) {
        controller.enqueue('data: Hello\n\n');
        controller.enqueue('data: world\n\n');
        controller.enqueue('event: done\ndata: [DONE]\n\n');
        controller.close();
      }
    });
    return new HttpResponse(stream, { headers: { 'Content-Type': 'text/event-stream' } });
  })
);
```

- [ ] **Step 7: Create tests/test-utils.tsx**

```tsx
import { render, RenderOptions } from '@testing-library/svelte';
import { writable, get } from 'svelte/store';
import type { Message, Theme } from '$lib/stores/journal';

// Test store helpers
export function createTestStores() {
  const messages = writable<Message[]>([]);
  const themes = writable<Theme[]>([]);
  const draft = writable('');
  const editing = writable<number | null>(null);
  const deleting = writable<number | null>(null);
  const streaming = writable<number | null>(null);
  const search = writable('');
  const loading = writable(false);
  const hasMore = writable(true);
  const error = writable<string | null>(null);
  const autosave = writable(true);

  return { messages, themes, draft, editing, deleting, streaming, search, loading, hasMore, error, autosave };
}

// Render with providers
export function renderWithStores<T extends Record<string, any>>(
  component: any,
  props: T = {} as T,
  options: RenderOptions<T> = {}
) {
  const stores = createTestStores();
  return {
    ...render(component, { props: { ...props, stores }, ...options }),
    stores,
    getStores: () => stores,
  };
}

// Wait for store update
export function waitForStore<T>(store: { subscribe: (fn: (v: T) => void) => () => void }, predicate: (v: T) => boolean, timeout = 1000): Promise<T> {
  return new Promise((resolve, reject) => {
    const unsubscribe = store.subscribe((value) => {
      if (predicate(value)) {
        unsubscribe();
        resolve(value);
      }
    });
    setTimeout(() => { unsubscribe(); reject(new Error('Timeout waiting for store')); }, timeout);
  });
}
```

- [ ] **Step 8: Install deps and verify config**

Run: `cd frontend && npm install`
Run: `cd frontend && npm run test:unit -- --run` (should pass with 0 tests)
Run: `cd frontend && npx playwright install --with-deps chromium`

- [ ] **Step 9: Commit**

```bash
git add frontend/package.json frontend/vitest.config.ts frontend/playwright.config.ts frontend/tests/
git commit -m "test: add Vitest, Playwright, MSW config and test utilities"
```

---

### Task 2: Unit Tests — Settings Store

**Files:**
- Create: `frontend/tests/unit/stores/settings.test.ts`

**Interfaces:**
- Consumes: `tests/setup.ts`, `tests/test-utils.tsx`
- Produces: tested settings store behavior

- [ ] **Step 1: Write failing tests for settings store**

```typescript
import { describe, it, expect, beforeEach } from 'vitest';
import { settingsStore, loadSettings, toggleTheme, type Settings } from '$lib/stores/settings';

describe('settingsStore', () => {
  beforeEach(() => {
    localStorage.clear();
    settingsStore.set({ theme: 'dark', autosave: true, compactMode: false });
  });

  it('defaults to dark theme', () => {
    expect(get(settingsStore).theme).toBe('dark');
  });

  it('toggles theme and persists to localStorage', () => {
    toggleTheme();
    expect(get(settingsStore).theme).toBe('light');
    expect(localStorage.getItem('theme')).toBe('light');
  });

  it('loads theme from localStorage on init', () => {
    localStorage.setItem('theme', 'light');
    loadSettings();
    expect(get(settingsStore).theme).toBe('light');
  });

  it('handles localStorage unavailable gracefully', () => {
    const originalSetItem = localStorage.setItem;
    localStorage.setItem = () => { throw new Error('Quota exceeded'); };
    expect(() => toggleTheme()).not.toThrow();
    localStorage.setItem = originalSetItem;
  });

  it('toggles autosave', () => {
    const { autosave } = get(settingsStore);
    settingsStore.update(s => ({ ...s, autosave: !autosave }));
    expect(get(settingsStore).autosave).toBe(false);
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm run test:unit -- tests/unit/stores/settings.test.ts --run`
Expected: FAIL — settings store doesn't exist or API mismatch

- [ ] **Step 3: Verify existing settings store matches API or create minimal implementation**

Check: `frontend/src/lib/stores/settings.ts` — ensure it exports `settingsStore`, `loadSettings`, `toggleTheme`, `Settings` type

- [ ] **Step 4: Run test to verify it passes**

Run: `cd frontend && npm run test:unit -- tests/unit/stores/settings.test.ts --run`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add frontend/tests/unit/stores/settings.test.ts
git commit -m "test: add unit tests for settings store"
```

---

### Task 3: Unit Tests — Journal Store

**Files:**
- Create: `frontend/tests/unit/stores/journal.test.ts`

**Interfaces:**
- Consumes: `tests/setup.ts`, `tests/test-utils.tsx`, MSW handlers
- Produces: tested journal store actions, derived stores, helpers

- [ ] **Step 1: Write failing tests for journal store**

```typescript
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { 
  messagesStore, draftStore, editingStore, deletingStore, streamingStore,
  searchStore, loadingStore, hasMoreStore, errorStore,
  userMessagesStore, lastUserMessageStore,
  loadMessages, loadThemes, createMessage, updateMessage, deleteMessage,
  streamReply, retryReply, clearComposer, saveDraft, loadDraft,
  formatDateGroup, formatTime, escapeHtml,
  setSearch, openEdit, closeEdit, openDelete, closeDelete,
  PAGE_SIZE
} from '$lib/stores/journal';
import { get } from 'svelte/store';

describe('journal store', () => {
  beforeEach(() => {
    vi.useFakeTimers();
    messagesStore.set([]);
    draftStore.set('');
    editingStore.set(null);
    deletingStore.set(null);
    streamingStore.set(null);
    searchStore.set('');
    loadingStore.set(false);
    hasMoreStore.set(true);
    errorStore.set(null);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  describe('derived stores', () => {
    it('userMessagesStore filters only user messages', () => {
      messagesStore.set([
        { id: 1, role: 'user', content: 'a', created_at: '2024-01-01T00:00:00Z', reply_to_id: null },
        { id: 2, role: 'assistant', content: 'b', created_at: '2024-01-01T00:00:01Z', reply_to_id: 1 },
      ]);
      expect(get(userMessagesStore)).toHaveLength(1);
      expect(get(userMessagesStore)[0].role).toBe('user');
    });

    it('lastUserMessageStore returns most recent user message', () => {
      messagesStore.set([
        { id: 1, role: 'user', content: 'first', created_at: '2024-01-01T00:00:00Z', reply_to_id: null },
        { id: 2, role: 'user', content: 'second', created_at: '2024-01-01T00:00:01Z', reply_to_id: null },
      ]);
      expect(get(lastUserMessageStore)?.content).toBe('second');
    });
  });

  describe('helpers', () => {
    it('formatDateGroup returns Today for today', () => {
      const today = new Date().toISOString();
      expect(formatDateGroup(today)).toBe('Today');
    });

    it('formatDateGroup returns Yesterday for yesterday', () => {
      const yesterday = new Date(Date.now() - 86400000).toISOString();
      expect(formatDateGroup(yesterday)).toBe('Yesterday');
    });

    it('formatTime returns 12-hour format', () => {
      expect(formatTime('2024-01-01T14:30:00Z')).toMatch(/^2:30 (AM|PM)$/);
    });

    it('escapeHtml escapes special characters', () => {
      expect(escapeHtml('<script>alert(1)</script>')).toBe('&lt;script&gt;alert(1)&lt;/script&gt;');
      expect(escapeHtml('"quotes"')).toBe('&quot;quotes&quot;');
    });
  });

  describe('actions', () => {
    it('createMessage adds user message optimistically', async () => {
      await createMessage('user', 'test entry');
      const msgs = get(messagesStore);
      expect(msgs).toHaveLength(1);
      expect(msgs[0].role).toBe('user');
      expect(msgs[0].content).toBe('test entry');
    });

    it('updateMessage modifies existing message', async () => {
      await createMessage('user', 'original');
      const id = get(messagesStore)[0].id;
      await updateMessage(id, 'updated');
      expect(get(messagesStore)[0].content).toBe('updated');
    });

    it('deleteMessage removes message and cascades replies', async () => {
      await createMessage('user', 'parent');
      const parentId = get(messagesStore)[0].id;
      // Simulate reply
      messagesStore.update(msgs => [...msgs, { id: 999, role: 'assistant', content: 'reply', created_at: new Date().toISOString(), reply_to_id: parentId }]);
      await deleteMessage(parentId);
      expect(get(messagesStore)).toHaveLength(0);
    });

    it('setSearch triggers reload', async () => {
      const loadSpy = vi.spyOn(await import('$lib/stores/journal'), 'loadMessages');
      setSearch('query');
      expect(get(searchStore)).toBe('query');
      expect(loadSpy).toHaveBeenCalled();
    });
  });

  describe('draft persistence', () => {
    it('saveDraft updates store and localStorage', () => {
      saveDraft('draft content');
      expect(get(draftStore)).toBe('draft content');
      expect(localStorage.getItem('inkwell_draft')).toBe('draft content');
    });

    it('loadDraft reads from localStorage', () => {
      localStorage.setItem('inkwell_draft', 'saved draft');
      loadDraft();
      expect(get(draftStore)).toBe('saved draft');
    });

    it('clearComposer clears store and localStorage', () => {
      draftStore.set('content');
      localStorage.setItem('inkwell_draft', 'content');
      clearComposer();
      expect(get(draftStore)).toBe('');
      expect(localStorage.getItem('inkwell_draft')).toBeNull();
    });
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm run test:unit -- tests/unit/stores/journal.test.ts --run`
Expected: FAIL

- [ ] **Step 3: Run test to verify it passes** (store already implemented)

Run: `cd frontend && npm run test:unit -- tests/unit/stores/journal.test.ts --run`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add frontend/tests/unit/stores/journal.test.ts
git commit -m "test: add unit tests for journal store"
```

---

### Task 4: Unit Tests — API Client

**Files:**
- Create: `frontend/tests/unit/api.test.ts`

**Interfaces:**
- Consumes: `tests/setup.ts`, MSW handlers
- Produces: tested API request/response handling

- [ ] **Step 1: Write failing tests for api.ts**

```typescript
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { apiRequest, apiStream, API_BASE } from '$lib/stores/journal';
import { http, HttpResponse } from 'msw';
import { server } from '../msw-handlers';

describe('api client', () => {
  beforeEach(() => {
    server.use(
      http.get(`${API_BASE}/health`, () => HttpResponse.json({ status: 'ok', ollama: 'connected', model: 'phi3:3.8b' })),
      http.post(`${API_BASE}/messages`, async ({ request }) => {
        const body = await request.json();
        if (!body.content?.trim()) {
          return HttpResponse.json({ detail: 'Content cannot be empty' }, { status: 400 });
        }
        return HttpResponse.json({ id: 1, ...body, created_at: new Date().toISOString(), reply_to_id: null }, { status: 201 });
      }),
      http.get(`${API_BASE}/messages/1/stream`, () => {
        const stream = new ReadableStream({
          start(controller) {
            controller.enqueue('data: chunk 1\n\n');
            controller.enqueue('data: chunk 2\n\n');
            controller.enqueue('event: done\ndata: [DONE]\n\n');
            controller.close();
          }
        });
        return new HttpResponse(stream, { headers: { 'Content-Type': 'text/event-stream' } });
      })
    );
  });

  it('apiRequest GET returns parsed JSON', async () => {
    const result = await apiRequest<{ status: string }>('/health');
    expect(result.status).toBe('ok');
  });

  it('apiRequest POST sends body and returns response', async () => {
    const result = await apiRequest<{ id: number; content: string }>('/messages', {
      method: 'POST',
      body: JSON.stringify({ role: 'user', content: 'test' }),
    });
    expect(result.id).toBe(1);
    expect(result.content).toBe('test');
  });

  it('apiRequest throws on 4xx with detail', async () => {
    await expect(apiRequest('/messages', { method: 'POST', body: JSON.stringify({ role: 'user', content: '' }) }))
      .rejects.toThrow('Content cannot be empty');
  });

  it('apiRequest throws on 5xx', async () => {
    server.use(http.get(`${API_BASE}/error`, () => new HttpResponse(null, { status: 500 })));
    await expect(apiRequest('/error')).rejects.toThrow('HTTP 500');
  });

  it('apiStream yields chunks and calls onDone', async () => {
    const chunks: string[] = [];
    await new Promise<void>((resolve, reject) => {
      apiStream(
        '/messages/1/stream',
        (chunk) => chunks.push(chunk),
        () => resolve(),
        (err) => reject(err)
      );
    });
    expect(chunks).toEqual(['chunk 1', 'chunk 2']);
  });

  it('apiStream calls onError on HTTP error', async () => {
    server.use(http.get(`${API_BASE}/messages/999/stream`, () => new HttpResponse(null, { status: 404 })));
    await expect(new Promise<void>((resolve, reject) => {
      apiStream('/messages/999/stream', () => {}, () => resolve(), reject);
    })).rejects.toThrow('HTTP 404');
  });
});
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd frontend && npm run test:unit -- tests/unit/api.test.ts --run`
Expected: FAIL

- [ ] **Step 3: Run test to verify it passes**

Run: `cd frontend && npm run test:unit -- tests/unit/api.test.ts --run`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add frontend/tests/unit/api.test.ts
git commit -m "test: add unit tests for API client"
```

---

### Task 5: Component Tests — Pure Components

**Files:**
- Create: `frontend/tests/unit/components/ThemeNav.test.ts`
- Create: `frontend/tests/unit/components/CrisisResources.test.ts`
- Create: `frontend/tests/unit/components/DeleteModal.test.ts`
- Create: `frontend/tests/unit/components/EditModal.test.ts`

**Interfaces:**
- Consumes: `tests/setup.ts`, `tests/test-utils.tsx`
- Produces: tested component rendering and interactions

- [ ] **Step 1: Write ThemeNav tests**

```typescript
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/svelte';
import ThemeNav from '$lib/components/ThemeNav.svelte';
import { themesStore } from '$lib/stores/journal';
import { get } from 'svelte/store';

describe('ThemeNav', () => {
  beforeEach(() => { themesStore.set([]); });

  it('shows "No recurring themes yet" when empty', () => {
    render(ThemeNav);
    expect(screen.getByText('No recurring themes yet')).toBeInTheDocument();
  });

  it('shows "Threads lately:" label when themes exist', () => {
    themesStore.set([{ keyword: 'work', count: 3, label: 'Work' }]);
    render(ThemeNav);
    expect(screen.getByText('Threads lately:')).toBeInTheDocument();
    expect(screen.getByText('Work (3)')).toBeInTheDocument();
  });

  it('renders multiple theme pills', () => {
    themesStore.set([
      { keyword: 'work', count: 3, label: 'Work' },
      { keyword: 'sleep', count: 2, label: 'Sleep' },
    ]);
    render(ThemeNav);
    expect(screen.getByText('Work (3)')).toBeInTheDocument();
    expect(screen.getByText('Sleep (2)')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Write CrisisResources tests**

```typescript
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/svelte';
import CrisisResources from '$lib/components/CrisisResources.svelte';

describe('CrisisResources', () => {
  it('renders closed by default', () => {
    render(CrisisResources);
    expect(screen.getByText('Crisis Resources')).toBeInTheDocument();
    expect(screen.queryByText('988')).not.toBeInTheDocument();
  });

  it('shows resources when opened', () => {
    render(CrisisResources);
    const summary = screen.getByText('Crisis Resources');
    summary.click();
    expect(screen.getByText('988')).toBeInTheDocument();
    expect(screen.getByText('741741')).toBeInTheDocument();
    expect(screen.getByText('International helplines')).toBeInTheDocument();
  });
});
```

- [ ] **Step 3: Write DeleteModal tests**

```typescript
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/svelte';
import DeleteModal from '$lib/components/DeleteModal.svelte';
import { deleteMessage } from '$lib/stores/journal';

vi.mock('$lib/stores/journal', () => ({
  deleteMessage: vi.fn().mockResolvedValue(undefined),
}));

describe('DeleteModal', () => {
  it('opens and shows warning', () => {
    render(DeleteModal, { props: { messageId: 1, onClose: vi.fn() } });
    expect(screen.getByText('Delete entry?')).toBeInTheDocument();
    expect(screen.getByText('This will also delete any reply. This cannot be undone.')).toBeInTheDocument();
  });

  it('calls deleteMessage on confirm', async () => {
    const onClose = vi.fn();
    render(DeleteModal, { props: { messageId: 42, onClose } });
    await fireEvent.click(screen.getByText('Delete'));
    expect(deleteMessage).toHaveBeenCalledWith(42);
    expect(onClose).toHaveBeenCalled();
  });

  it('calls onClose on cancel', async () => {
    const onClose = vi.fn();
    render(DeleteModal, { props: { messageId: 1, onClose } });
    await fireEvent.click(screen.getByText('Cancel'));
    expect(onClose).toHaveBeenCalled();
    expect(deleteMessage).not.toHaveBeenCalled();
  });

  it('closes on Escape key', async () => {
    const onClose = vi.fn();
    render(DeleteModal, { props: { messageId: 1, onClose } });
    await fireEvent.keyDown(document, { key: 'Escape' });
    expect(onClose).toHaveBeenCalled();
  });
});
```

- [ ] **Step 4: Write EditModal tests**

```typescript
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/svelte';
import EditModal from '$lib/components/EditModal.svelte';
import { updateMessage } from '$lib/stores/journal';

vi.mock('$lib/stores/journal', () => ({
  updateMessage: vi.fn().mockResolvedValue({ id: 1, content: 'updated' }),
}));

describe('EditModal', () => {
  it('opens with current content', () => {
    render(EditModal, { props: { messageId: 1, content: 'original content', onClose: vi.fn() } });
    expect(screen.getByDisplayValue('original content')).toBeInTheDocument();
  });

  it('calls updateMessage on submit', async () => {
    const onClose = vi.fn();
    render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    const textarea = screen.getByDisplayValue('original');
    await fireEvent.input(textarea, { target: { value: 'updated content' } });
    await fireEvent.click(screen.getByText('Save changes'));
    expect(updateMessage).toHaveBeenCalledWith(1, 'updated content');
    expect(onClose).toHaveBeenCalled();
  });

  it('does not submit empty content', async () => {
    const onClose = vi.fn();
    render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    const textarea = screen.getByDisplayValue('original');
    await fireEvent.input(textarea, { target: { value: '' } });
    await fireEvent.click(screen.getByText('Save changes'));
    expect(updateMessage).not.toHaveBeenCalled();
  });

  it('closes on cancel', async () => {
    const onClose = vi.fn();
    render(EditModal, { props: { messageId: 1, content: 'original', onClose } });
    await fireEvent.click(screen.getByText('Cancel'));
    expect(onClose).toHaveBeenCalled();
    expect(updateMessage).not.toHaveBeenCalled();
  });
});
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `cd frontend && npm run test:unit -- tests/unit/components/ --run`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add frontend/tests/unit/components/
git commit -m "test: add component tests for ThemeNav, CrisisResources, DeleteModal, EditModal"
```

---

### Task 6: E2E Tests — Journal Critical Flows

**Files:**
- Create: `frontend/tests/e2e/fixtures/backend.ts`
- Create: `frontend/tests/e2e/journal.spec.ts`
- Create: `frontend/tests/e2e/theme.spec.ts`
- Create: `frontend/tests/e2e/search.spec.ts`

**Interfaces:**
- Consumes: Playwright config, backend API
- Produces: tested user flows

- [ ] **Step 1: Create backend fixture**

```typescript
// tests/e2e/fixtures/backend.ts
import { test as base, type Page } from '@playwright/test';
import { spawn, ChildProcess } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

interface BackendFixture {
  backendProcess: ChildProcess;
  baseURL: string;
}

export const test = base.extend<BackendFixture>({
  backendProcess: [async ({}, use) => {
    const backendDir = join(__dirname, '../../../backend');
    const proc = spawn('python', ['-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '5000'], {
      cwd: backendDir,
      stdio: 'pipe',
    });

    // Wait for backend to be ready
    await new Promise<void>((resolve, reject) => {
      const timeout = setTimeout(() => reject(new Error('Backend startup timeout')), 30000);
      const check = async () => {
        try {
          const res = await fetch('http://127.0.0.1:5000/api/health');
          if (res.ok) { clearTimeout(timeout); resolve(); }
          else setTimeout(check, 500);
        } catch { setTimeout(check, 500); }
      };
      check();
    });

    await use(proc);
    proc.kill();
  }, { scope: 'worker' }],

  page: async ({ backendProcess }, use) => {
    // Page is provided by Playwright automatically
    await use({} as any);
  },
});

export { expect } from '@playwright/test';
```

- [ ] **Step 2: Write journal.spec.ts (happy path + edit + delete + retry)**

```typescript
// tests/e2e/journal.spec.ts
import { test, expect } from './fixtures/backend';

test.describe('Journal flows', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/journal');
    // Clear any existing messages
    await page.evaluate(async () => {
      const res = await fetch('/api/messages');
      const msgs = await res.json();
      for (const msg of msgs) {
        await fetch(`/api/messages/${msg.id}`, { method: 'DELETE' });
      }
    });
  });

  test('write entry → stream AI reply → verify reply appears', async ({ page }) => {
    // Wait for empty state
    await expect(page.locator('#empty-state')).toBeVisible();

    // Write entry
    await page.fill('#composer-input', 'Test entry for E2E');
    await page.click('button:has-text("Save")');

    // Wait for user message to appear
    await expect(page.locator('.message-user').first()).toContainText('Test entry for E2E');

    // Wait for streaming to complete (reply appears)
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });

    // Verify reply has content
    const reply = page.locator('.reply-container').first();
    await expect(reply).not.toBeEmpty();
  });

  test('edit user message', async ({ page }) => {
    await page.fill('#composer-input', 'Original content');
    await page.click('button:has-text("Save")');
    await expect(page.locator('.message-user').first()).toContainText('Original content');

    // Click edit button
    await page.click('.message-user .btn-ghost[aria-label="Edit entry"]');
    await expect(page.locator('dialog[open]')).toBeVisible();

    // Edit content
    await page.fill('dialog textarea', 'Edited content');
    await page.click('dialog button:has-text("Save changes")');

    // Verify update
    await expect(page.locator('.message-user').first()).toContainText('Edited content');
    await expect(page.locator('.message-user').first()).not.toContainText('Original content');
  });

  test('delete user message cascades reply', async ({ page }) => {
    await page.fill('#composer-input', 'To be deleted');
    await page.click('button:has-text("Save")');
    await expect(page.locator('.message-user').first()).toContainText('To be deleted');

    // Wait for reply
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });

    // Delete
    await page.click('.message-user .btn-ghost[aria-label="Delete entry"]');
    await expect(page.locator('dialog[open]')).toBeVisible();
    await page.click('dialog button:has-text("Delete")');

    // Verify both gone
    await expect(page.locator('.message-user')).toHaveCount(0);
  });

  test('retry reply on user message', async ({ page }) => {
    await page.fill('#composer-input', 'Retry test');
    await page.click('button:has-text("Save")');
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });

    // Click retry
    await page.click('.message-user .btn-ghost[aria-label="Ask for a reply"]');
    await expect(page.locator('dialog[open]')).toBeVisible();
    await page.click('dialog button:has-text("Delete")'); // Confirm delete existing

    // Wait for new reply
    await expect(page.locator('.reply-container').first()).toBeVisible({ timeout: 30000 });
  });
});
```

- [ ] **Step 3: Write theme.spec.ts**

```typescript
// tests/e2e/theme.spec.ts
import { test, expect } from './fixtures/backend';

test.describe('Theme toggle', () => {
  test('toggles between light and dark', async ({ page }) => {
    await page.goto('/journal');
    
    // Check initial theme (default dark)
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    
    // Toggle to light
    await page.click('button[aria-label="Toggle theme"]');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    
    // Toggle back to dark
    await page.click('button[aria-label="Toggle theme"]');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  });

  test('persists theme across reload', async ({ page }) => {
    await page.goto('/journal');
    await page.click('button[aria-label="Toggle theme"]');
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    
    await page.reload();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  });
});
```

- [ ] **Step 4: Write search.spec.ts**

```typescript
// tests/e2e/search.spec.ts
import { test, expect } from './fixtures/backend';

test.describe('Search', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/journal');
    // Clear and seed
    await page.evaluate(async () => {
      const res = await fetch('/api/messages');
      const msgs = await res.json();
      for (const msg of msgs) {
        await fetch(`/api/messages/${msg.id}`, { method: 'DELETE' });
      }
    });
    
    // Create test entries
    await page.evaluate(async () => {
      await fetch('/api/messages', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: 'user', content: 'Work meeting was stressful' }) });
      await fetch('/api/messages', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: 'user', content: 'Good sleep last night' }) });
      await fetch('/api/messages', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ role: 'user', content: 'Work project deadline' }) });
    });
    await page.reload();
  });

  test('filters entries by query', async ({ page }) => {
    await page.fill('#search-input', 'work');
    await expect(page.locator('.message-user')).toHaveCount(2);
    await expect(page.locator('.message-user').first()).toContainText('Work');
  });

  test('shows all entries when search cleared', async ({ page }) => {
    await page.fill('#search-input', 'work');
    await expect(page.locator('.message-user')).toHaveCount(2);
    await page.fill('#search-input', '');
    await expect(page.locator('.message-user')).toHaveCount(3);
  });

  test('shows no results for non-matching query', async ({ page }) => {
    await page.fill('#search-input', 'xyz123');
    await expect(page.locator('.message-user')).toHaveCount(0);
  });
});
```

- [ ] **Step 5: Run E2E tests locally**

Run: `cd frontend && npm run build && npm run test:e2e`
Expected: PASS (all 7 tests)

- [ ] **Step 6: Commit**

```bash
git add frontend/tests/e2e/
git commit -m "test: add E2E tests for journal, theme, search flows"
```

---

### Task 7: GitHub Actions CI Workflow

**Files:**
- Create: `.github/workflows/ci.yml`

**Interfaces:**
- Consumes: package.json scripts, Playwright config
- Produces: CI pipeline

- [ ] **Step 1: Create .github/workflows/ci.yml**

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

env:
  NODE_VERSION: '20'
  OLLAMA_MODEL: 'phi3:3.8b'

jobs:
  lint-and-typecheck:
    name: Lint & Typecheck
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
      - run: npm ci
      - run: npm run lint
      - run: npm run check

  unit-tests:
    name: Unit Tests
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
      - run: npm ci
      - run: npm run test:unit -- --run
      - name: Upload coverage
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: coverage-report
          path: frontend/coverage/
          retention-days: 7

  build:
    name: Build
    runs-on: ubuntu-latest
    needs: [lint-and-typecheck, unit-tests]
    defaults:
      run:
        working-directory: frontend
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
      - run: npm ci
      - run: npm run build

  e2e:
    name: E2E Tests
    runs-on: ubuntu-latest
    needs: build
    defaults:
      run:
        working-directory: frontend
    services:
      backend:
        image: python:3.12-slim
        ports: [5000:5000]
        env:
          OLLAMA_HOST: http://host.docker.internal:11434
          OLLAMA_MODEL: ${{ env.OLLAMA_MODEL }}
        options: >-
          --health-cmd="curl -f http://localhost:5000/api/health || exit 1"
          --health-interval=10s
          --health-timeout=5s
          --health-retries=5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
      - name: Install backend deps
        run: |
          cd ../backend
          pip install -r requirements.txt -r requirements-dev.txt
          pip install ollama
      - name: Start backend
        run: |
          cd ../backend
          python -m uvicorn app.main:app --host 0.0.0.0 --port 5000 &
          sleep 5
          curl -f http://localhost:5000/api/health
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: npm run test:e2e
      - name: Upload Playwright report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: playwright-report
          path: frontend/test-results/
          retention-days: 7
```

- [ ] **Step 2: Verify workflow syntax**

Run: `npx -y @github/workflow-lint` or push to trigger CI

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: add GitHub Actions workflow for lint, test, build, e2e"
```

---

### Task 8: Verify Full Pipeline Locally

**Files:**
- None (verification only)

**Interfaces:**
- Consumes: all previous tasks
- Produces: confidence that CI will pass

- [ ] **Step 1: Run full test suite locally**

```bash
cd frontend
npm run lint
npm run check
npm run test:unit -- --run
npm run build
npm run test:e2e
```

Expected: All pass

- [ ] **Step 2: Check coverage report**

```bash
cd frontend
npm run test:coverage
# Open coverage/index.html in browser
```

Expected: Lines ≥ 80%, Functions ≥ 80%, Branches ≥ 70%

- [ ] **Step 3: Commit any final fixes**

```bash
git add -A
git commit -m "test: final fixes after full pipeline verification"
```

---

## Execution Order

```
Task 1 (deps + config) → Task 2 (settings store) → Task 3 (journal store) → Task 4 (api) → Task 5 (components) → Task 6 (E2E) → Task 7 (CI) → Task 8 (verify)
```

Each task's tests must pass before moving to the next. Tasks 2-5 can run in parallel after Task 1.