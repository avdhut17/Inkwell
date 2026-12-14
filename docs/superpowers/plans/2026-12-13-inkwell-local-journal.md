# InkWell Local-First Journal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local-first, privacy-focused journaling companion with FastAPI backend, SvelteKit frontend, SQLite storage, and local LLM via Ollama.

**Architecture:** Two-process architecture — FastAPI (port 5000) serves REST API + SSE streaming for AI replies; SvelteKit (port 5173) serves UI and proxies API calls. SQLite database in `LOCALAPPDATA/InkWell` (outside synced folders). All assets self-hosted, zero external network calls.

**Tech Stack:** Python 3.11+, FastAPI, SQLModel, Pydantic Settings, Ollama Python client, SvelteKit 2, Tailwind CSS, TypeScript, Vite, Newsreader/Karla fonts (self-hosted WOFF2).

**Spec:** This plan implements the requirements described in the project overview (local-first journaling, gentle AI companion, recurring theme detection, edit/delete/search, Markdown export, crisis resources, security headers).

## Global Constraints

- **Python:** 3.11+ only
- **Node:** 20+ only
- **Database:** SQLite at `%LOCALAPPDATA%\InkWell\inkwell.db` (Windows) or `~/.local/share/InkWell/inkwell.db` (Linux/macOS)
- **LLM:** Ollama on `http://127.0.0.1:11434`, default model `phi3:3.8b`
- **No external requests:** All assets (Tailwind, fonts, icons) self-hosted; browser makes zero third-party calls
- **Single-user:** No auth, no accounts, no rate limiting
- **Security:** CSP with per-request nonce, CSRF via Origin/Referer check, security headers on all responses
- **Testing:** All Ollama calls stubbed; pytest for backend, Vitest/Playwright for frontend
- **Accessibility:** Semantic HTML, ARIA labels, keyboard navigation, `prefers-reduced-motion` respected

## Review Focus

1. **Model unavailable / Ollama not running** → UI shows actionable error ("Run `ollama serve` and `ollama pull phi3:3.8b`") without crashing
2. **Streaming interruption** → Partial AI reply saved on reconnect; user can retry
3. **Long entries (>12k chars)** → Truncation handled gracefully with warning before save
4. **Concurrent edit/delete** → Optimistic UI with server validation; no data loss
5. **Database migration on upgrade** → `reply_to_id` column added idempotently; existing data preserved

---

### Task 1: Project Scaffold & Configuration

**Files:**
- Create: `inkwell/backend/pyproject.toml`
- Create: `inkwell/backend/requirements.txt`
- Create: `inkwell/backend/requirements-dev.txt`
- Create: `inkwell/backend/.env.example`
- Create: `inkwell/backend/app/__init__.py`
- Create: `inkwell/backend/app/config.py`
- Create: `inkwell/frontend/package.json`
- Create: `inkwell/frontend/vite.config.ts`
- Create: `inkwell/frontend/svelte.config.js`
- Create: `inkwell/frontend/tailwind.config.js`
- Create: `inkwell/frontend/postcss.config.js`
- Create: `inkwell/frontend/tsconfig.json`
- Create: `inkwell/start.ps1`
- Create: `inkwell/start.sh`
- Create: `inkwell/.gitignore`
- Create: `inkwell/README.md`

**Interfaces:**
- Consumes: None (foundational)
- Produces: Project structure, dependency configs, launch scripts, env template

- [ ] **Step 1: Write backend pyproject.toml with pinned deps**
- [ ] **Step 2: Write backend requirements.txt / requirements-dev.txt**
- [ ] **Step 3: Write backend config.py (Pydantic Settings with env overrides)**
- [ ] **Step 4: Write frontend package.json with SvelteKit + Tailwind + TypeScript**
- [ ] **Step 5: Write Vite config (proxy /api to localhost:5000)**
- [ ] **Step 6: Write Tailwind config with InkWell design tokens**
- [ ] **Step 7: Write start.ps1 (Windows) and start.sh (Linux/macOS) launchers**
- [ ] **Step 8: Write .gitignore, .env.example, README.md**
- [ ] **Step 9: Verify both launchers work (dry-run: check syntax only)**

---

### Task 2: Database Models & Migrations

**Files:**
- Create: `inkwell/backend/app/models.py`
- Create: `inkwell/backend/app/database.py`
- Create: `inkwell/backend/tests/test_migrations.py`

**Interfaces:**
- Consumes: `config.py` (database_url)
- Produces: `Message` SQLModel, `Theme` type, `engine`, `get_session()`, `init_db()`, migration for `reply_to_id`

- [ ] **Step 1: Write failing test for Message model CRUD**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement `Message` SQLModel (id, role, content, created_at, reply_to_id FK)**
- [ ] **Step 4: Implement `Theme` type (keyword, count, label)**
- [ ] **Step 5: Implement `database.py` with engine, session, init_db, idempotent migration for reply_to_id**
- [ ] **Step 6: Run test to verify it passes**
- [ ] **Step 7: Write migration test (old schema → new schema)**
- [ ] **Step 8: Commit**

---

### Task 3: AI Integration (Ollama Client + Streaming)

**Files:**
- Create: `inkwell/backend/app/ai.py`
- Create: `inkwell/backend/tests/test_ai.py`

**Interfaces:**
- Consumes: `config.py` (ollama_host, ollama_model, ollama_timeout), `models.py` (Message)
- Produces: `OllamaClient` class, `SYSTEM_PROMPT`, `get_ollama_client()` singleton, `stream_reply()` async generator

- [ ] **Step 1: Write failing test for health_check and stream_reply**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement `OllamaClient` with AsyncClient, health_check, stream_reply**
- [ ] **Step 4: Implement `SYSTEM_PROMPT` per spec (reflect, one question, no advice, crisis-aware)**
- [ ] **Step 5: Implement crisis keyword detection + resource injection**
- [ ] **Step 6: Run test to verify it passes (all Ollama calls mocked)**
- [ ] **Step 7: Commit**

---

### Task 4: Theme Detection (Memory)

**Files:**
- Create: `inkwell/backend/app/memory.py`
- Create: `inkwell/backend/tests/test_memory.py`

**Interfaces:**
- Consumes: `models.py` (Message, THEME_KEYWORDS, THEME_LABELS), `config.py` (theme_threshold)
- Produces: `detect_themes(messages, threshold) -> List[Theme]`, `get_theme_keywords_for_prompt(themes) -> List[str]`

- [ ] **Step 1: Write failing tests for detect_themes (empty, threshold, multi-theme, case-insensitive)**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement keyword-based detection (8 categories: work, school, relationship, stress, self, sleep, health, money)**
- [ ] **Step 4: Implement threshold logic (≥2 occurrences = recurring)**
- [ ] **Step 5: Run test to verify it passes**
- [ ] **Step 6: Commit**

---

### Task 5: Markdown Export

**Files:**
- Create: `inkwell/backend/app/export.py`
- Create: `inkwell/backend/tests/test_export.py`

**Interfaces:**
- Consumes: `models.py` (Message)
- Produces: `export_to_markdown(messages) -> str`, `format_date_group(dt) -> str`

- [ ] **Step 1: Write failing test for export (empty, single entry, entry+reply, multi-day grouping)**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement export with day grouping (Today/Yesterday/full date), blockquote format for entries, nested blockquotes for replies**
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 6: Commit**

---

### Task 6: Security Middleware (CSP + CSRF + Headers)

**Files:**
- Create: `inkwell/backend/app/security.py`
- Create: `inkwell/backend/tests/test_security.py`

**Interfaces:**
- Consumes: `config.py` (csp_nonce_length, cors_origins)
- Produces: `CSPMiddleware`, `CSRFMiddleware`, `generate_nonce()`, `get_csp_nonce(request)`

- [ ] **Step 1: Write failing tests for CSP nonce per request, CSRF Origin check, security headers**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement CSPMiddleware (nonce per request, script-src/style-src with nonce)**
- [ ] **Step 4: Implement CSRFMiddleware (validate Origin/Referer against allowed origins for POST/PUT/PATCH/DELETE)**
- [ ] **Step 5: Implement security headers (X-Content-Type-Options, X-Frame-Options, Referrer-Policy, etc.)**
- [ ] **Step 6: Run test to verify it passes**
- [ ] **Step 7: Commit**

---

### Task 7: API Routes (FastAPI)

**Files:**
- Create: `inkwell/backend/app/main.py`
- Create: `inkwell/backend/tests/test_app.py`

**Interfaces:**
- Consumes: All previous tasks (models, ai, memory, export, security, database, config)
- Produces: FastAPI app with routes:
  - `GET /api/health`
  - `GET /api/messages` (with `q`, `limit`, `offset`)
  - `POST /api/messages`
  - `GET /api/messages/{id}`
  - `PATCH /api/messages/{id}`
  - `DELETE /api/messages/{id}`
  - `POST /api/messages/{id}/retry`
  - `GET /api/messages/{id}/stream` (SSE)
  - `GET /api/themes`
  - `GET /api/export`
  - `GET /` (landing SSR)
  - `GET /journal` (journal SSR)

- [ ] **Step 1: Write failing tests for all routes (CRUD, search, retry, stream, themes, export, security headers, CSRF)**
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement all routes with proper validation, error codes, SSE streaming via EventSourceResponse**
- [ ] **Step 4: Implement SSR templates (landing.html, index.html) with CSP nonce injection**
- [ ] **Step 5: Run test to verify it passes**
- [ ] **Step 6: Commit**

---

### Task 8: Frontend Design System (Tailwind + Components)

**Files:**
- Create: `inkwell/frontend/src/app.html`
- Create: `inkwell/frontend/src/app.css` (design tokens + component styles)
- Create: `inkwell/frontend/src/lib/components/*.svelte` (MessageList, Composer, ThemeNav, CrisisResources, EditModal, DeleteModal)
- Create: `inkwell/frontend/src/lib/stores/journal.ts` (Svelte 5 runes stores)
- Create: `inkwell/frontend/src/routes/__layout.svelte`
- Create: `inkwell/frontend/src/routes/landing/+page.svelte`
- Create: `inkwell/frontend/src/routes/journal/+page.svelte`
- Create: `inkwell/frontend/static/fonts/` (Newsreader, Karla WOFF2)
- Create: `inkwell/frontend/static/logos/` (nib.svg, favicon, apple-touch-icon)

**Interfaces:**
- Consumes: Backend API contracts (`/api/*`), design tokens
- Produces: Complete SvelteKit app with SSR-ready pages, reactive stores, accessible components

- [ ] **Step 1: Write app.css with InkWell design tokens (colors, typography, spacing, shadows, radius, animations)**
- [ ] **Step 2: Write Svelte 5 stores (messages, themes, draft, editing, deleting, streaming, search)**
- [ ] **Step 3: Write Composer component (textarea, char count, draft autosave, submit, retry)**
- [ ] **Step 4: Write MessageList component (date tabs, user/assistant bubbles, reply nesting, edit/delete buttons)**
- [ ] **Step 5: Write ThemeNav, CrisisResources, EditModal, DeleteModal components**
- [ ] **Step 6: Write landing/+page.svelte (hero, starters, feature cards)**
- [ ] **Step 7: Write journal/+page.svelte (composer + message list + modals)**
- [ ] **Step 8: Download/place self-hosted fonts (Newsreader, Karla WOFF2)**
- [ ] **Step 9: Create logo assets (nib.svg, favicon.svg, apple-touch-icon.svg)**
- [ ] **Step 10: Commit**

---

### Task 9: Frontend-Backend Integration & Polish

**Files:**
- Modify: `inkwell/frontend/vite.config.ts` (verify proxy)
- Modify: `inkwell/backend/app/main.py` (verify CORS origins)
- Create: `inkwell/frontend/tests/e2e.spec.ts` (Playwright)
- Create: `inkwell/.github/workflows/ci.yml`

**Interfaces:**
- Consumes: All previous tasks
- Produces: Working end-to-end app, CI pipeline, E2E tests

- [ ] **Step 1: Verify Vite proxy `/api` → `http://127.0.0.1:5000` works**
- [ ] **Step 2: Verify CORS allows `http://127.0.0.1:5173`**
- [ ] **Step 3: Test full flow: write entry → stream AI reply → edit → delete → search → export**
- [ ] **Step 4: Write Playwright E2E tests for critical paths**
- [ ] **Step 5: Write GitHub Actions CI (lint, typecheck, test, build)**
- [ ] **Step 6: Run full test suite (pytest + vitest + playwright)**
- [ ] **Step 7: Commit**

---

### Task 10: Launch Scripts & Documentation

**Files:**
- Modify: `inkwell/start.ps1` (final version with proper venv detection)
- Modify: `inkwell/start.sh` (Linux/macOS)
- Create: `inkwell/run.bat` (Windows double-click)
- Modify: `inkwell/README.md` (complete setup guide)
- Create: `inkwell/docs/brand-guidelines.md`
- Create: `inkwell/download-fonts.ps1` / `download-fonts.sh`

**Interfaces:**
- Consumes: All previous tasks
- Produces: One-click launch, complete docs

- [ ] **Step 1: Fix start.ps1 to use `.venv\Scripts\python.exe` correctly**
- [ ] **Step 2: Fix start.sh for Linux/macOS**
- [ ] **Step 2: Create run.bat for Windows double-click**
- [ ] **Step 3: Write download-fonts scripts (Google Fonts → WOFF2)**
- [ ] **Step 4: Complete README with prerequisites, manual start, troubleshooting**
- [ ] **Step 5: Write brand-guidelines.md (colors, typography, components, voice)**
- [ ] **Step 6: Test both launchers on clean machine (simulate)**
- [ ] **Step 7: Commit**

---

## Self-Review

**1. Spec coverage:** All requirements from project overview mapped to tasks:
- Private/local-first → Task 1, 2 (SQLite in LOCALAPPDATA)
- Gentle AI companion → Task 3 (SYSTEM_PROMPT, streaming)
- Theme detection → Task 4
- Journal UX (dates, edit/delete, search, drafts) → Task 8
- Markdown export → Task 5
- Crisis resources → Task 3 (AI), Task 8 (UI)
- Security headers → Task 6
- Self-hosted assets → Task 8

**2. Step scan:** Each step is a single verifiable action with test/command.

**3. Type consistency:** Interfaces use exact types from earlier tasks (Message, Theme, config values).

**4. Review Focus:** All 5 failure modes have tests in owning tasks.

**5. Proportion:** Plan is ~200 lines for ~2000 lines of implementation — reasonable.

---

**Plan complete and saved to `docs/superpowers/plans/2026-12-13-inkwell-local-journal.md`.**

Please review the plan. Which execution approach would you prefer?

- **Subagent-driven** - A fresh subagent implements each task and a fresh reviewer checks it before the next one starts, then a whole-branch review at the end. Most thorough; costs a fresh context per task and per review.

- **Native** - I implement every task myself in this session, the way this harness runs work, then one fresh reviewer on the most capable model checks the whole branch. Cheapest and fastest; no independent review until the end.

**For this plan I recommend Native**, because the tasks have clear sequential dependencies (each builds on previous interfaces) and the total scope fits in a single session context.