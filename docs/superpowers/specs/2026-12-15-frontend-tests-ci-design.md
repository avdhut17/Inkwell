# Frontend Tests + CI/CD Pipeline — Design Doc

## Intent & Why

Add a testing layer (unit + E2E) and CI pipeline to the InkWell frontend so regressions are caught before merge, and the team has confidence when refactoring or adding features.

**Why now:** The backend has 75 passing tests. The frontend has zero. As the UI grows (modals, streaming, theme switching, composer), manual testing becomes unreliable.

---

## Goals

- Unit/component tests for stores, utils, and pure components
- E2E tests for critical user flows (write entry → get reply → edit → delete)
- CI pipeline runs on every PR: lint → typecheck → unit tests → build → E2E
- Fast feedback: unit tests < 30s, E2E < 2min
- Zero flaky tests on main branch

## Non-Goals

- Visual regression testing (Chromatic/Percy)
- Performance budgets
- Cross-browser matrix (Chrome only for now)
- Contract testing with backend (backend already tested in isolation)

---

## Approaches Considered

| Approach | Trade-offs | Decision |
|----------|------------|----------|
| **Vitest + @testing-library/svelte + Playwright** | Standard SvelteKit stack, fast, good DX, runs in CI | ✅ **Chosen** |
| Jest + React Testing Library | Would need Babel/ts-jest config, slower, not Svelte-native | ❌ |
| Cypress instead of Playwright | Heavier, slower startup, less parallelizable | ❌ |
| Only E2E, no unit tests | Misses store logic, utils, edge cases; slower feedback | ❌ |
| Only unit tests, no E2E | Misses integration issues, routing, streaming SSE | ❌ |

---

## Test Strategy

### Unit/Component Tests (Vitest)

**What to test:**
- `src/lib/stores/journal.ts` — all actions, derived stores, helpers
- `src/lib/stores/settings.ts` — theme persistence, settings sync
- `src/lib/api.ts` — request/response handling, error mapping
- Pure components: `ThemeNav`, `CrisisResources`, `DeleteModal`, `EditModal`
- Utils: `formatDateGroup`, `formatTime`, `escapeHtml`

**What NOT to test:**
- Components with heavy DOM interaction (Composer, MessageList) — covered by E2E
- SvelteKit internals (routing, hydration)

### E2E Tests (Playwright)

**Critical flows:**
1. **Happy path**: Load journal → write entry → stream AI reply → verify reply appears
2. **Edit flow**: Click edit → change text → save → verify update
3. **Delete flow**: Click delete → confirm → verify removal + cascade
4. **Theme toggle**: Switch light/dark → verify persistence on reload
5. **Search**: Type query → verify filtered results
6. **Empty state**: Fresh DB → starters visible → click starter → pre-fills composer
7. **Retry reply**: Click retry on user message → new reply streams

**Test data strategy:**
- Use Playwright fixtures to seed backend via API before each test
- Clean up after each test (DELETE /api/messages)
- Run against local backend (started in CI)

---

## CI Pipeline (GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: CI
on: [push, pull_request]

jobs:
  lint-and-typecheck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run lint
      - run: cd frontend && npm run check

  unit-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run test:unit -- --run

  build:
    needs: [lint-and-typecheck, unit-tests]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: cd frontend && npm ci
      - run: cd frontend && npm run build

  e2e:
    needs: build
    runs-on: ubuntu-latest
    services:
      backend:
        image: python:3.12-slim
        ports: [5000:5000]
        # ... backend setup, run uvicorn
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - run: cd frontend && npm ci
      - run: npx playwright install --with-deps chromium
      - run: cd frontend && npm run test:e2e
```

---

## Dependencies to Add

```json
// frontend/package.json additions
"devDependencies": {
  "vitest": "^2.0.0",
  "@testing-library/svelte": "^5.0.0",
  "@testing-library/user-event": "^14.0.0",
  "jsdom": "^25.0.0",
  "@playwright/test": "^1.45.0",
  "msw": "^2.0.0"  // for API mocking in unit tests
}
```

---

## File Structure

```
frontend/
├── src/
│   ├── lib/
│   │   ├── stores/
│   │   │   ├── journal.ts
│   │   │   └── settings.ts
│   │   ├── api.ts
│   │   └── components/
│   ├── routes/
│   └── app.html
├── tests/
│   ├── unit/
│   │   ├── stores/
│   │   │   ├── journal.test.ts
│   │   │   └── settings.test.ts
│   │   ├── api.test.ts
│   │   ├── components/
│   │   │   ├── ThemeNav.test.ts
│   │   │   ├── CrisisResources.test.ts
│   │   │   ├── DeleteModal.test.ts
│   │   │   └── EditModal.test.ts
│   │   └── utils.test.ts
│   ├── e2e/
│   │   ├── journal.spec.ts
│   │   ├── theme.spec.ts
│   │   ├── search.spec.ts
│   │   └── fixtures/
│   │       └── backend.ts
│   ├── setup.ts          // Vitest global setup
│   └── test-utils.tsx    // Testing Library helpers
├── playwright.config.ts
├── vitest.config.ts
└── .github/workflows/ci.yml
```

---

## Constraints & Decisions

| Decision | Rationale |
|----------|-----------|
| **jsdom for unit tests** | Fast, no browser needed, sufficient for store/logic tests |
| **Playwright Chromium only** | CI speed; Firefox/WebKit locally if needed |
| **MSW for API mocking** | Realistic network behavior, shared fixtures for unit + E2E |
| **Backend as CI service** | Real integration, catches contract drift |
| **No snapshot testing** | Brittle; prefer explicit assertions |
| **Run unit tests in parallel** | Vitest does this by default |

---

## Open Questions (Theirs)

1. **CI runner**: GitHub Actions assumed. If using another (GitLab, Azure, local), workflow syntax changes.
2. **Backend in CI**: The pipeline above uses a Python container. Prefer a pre-built Docker image? Or run backend on host?
3. **Secrets**: Ollama model name in CI? Need `OLLAMA_MODEL` env var for backend health check.
4. **Coverage thresholds**: Enforce minimums (e.g., 80% lines) or just report?
5. **Deploy preview**: Want Netlify/Vercel preview deployments on PRs?

---

## Next Steps

1. **Approve this design** → I'll write the implementation plan
2. **Answer open questions** → I'll incorporate into plan
3. **I'll implement** in this order:
   - Add deps + config (vitest, playwright, msw)
   - Unit tests for stores + utils
   - Component tests for pure components
   - E2E fixtures + critical flows
   - GitHub Actions workflow
   - Verify locally, then push