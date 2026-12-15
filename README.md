# InkWell

A private, local-first journaling companion. You write; a local LLM reflects back what it heard and asks one gentle question. Nothing leaves your machine — no accounts, no cloud, no API keys, no telemetry.

## Philosophy

> "A quiet, single-user journaling companion. You write; a local model reflects back what it heard and asks one gentle question. Nothing leaves the machine — no API key, no cloud account, no terms page."

## Status at a Glance

- **What works now:** Journaling with local LLM reflection, search/edit/export, model picker and health check, backend and frontend tests, and CI.
- **Why it matters:** Your entries never leave your machine — no accounts, cloud sync, or telemetry.
- **How to run it:** Follow [Quick Start](#quick-start) below; you need Python 3.11+, Node 20+, and Ollama.
- **What's next:** The prioritised feature ideas under discussion (quality audit done).

## Tech Stack

| Layer | Technology |
|-------|------------|
| **Backend** | FastAPI + SQLModel (async, type-safe, auto OpenAPI) |
| **Frontend** | SvelteKit + Tailwind CSS (compile-time optimized, creative animations) |
| **Database** | SQLite (stored in `LOCALAPPDATA/InkWell` — outside synced folders) |
| **LLM Inference** | Ollama (supports any local model, default: `gemma3:4b`) |
| **Styling** | Tailwind CSS + custom design tokens (Newsreader/Karla fonts) |
| **Testing** | pytest (backend), Vitest/Playwright (frontend) — all Ollama calls stubbed |

## Quick Start

### Prerequisites

- **Python 3.11+** and **uv** (or pip)
- **Node.js 20+** and **npm**
- **Ollama** installed and model pulled

### Windows (PowerShell)

```powershell
# 1. Install Ollama & pull model
ollama pull gemma3:4b

# 2. Start everything (backend + frontend + Ollama)
.\start.ps1
```

### Linux/macOS (Bash)

```bash
# 1. Install Ollama & pull model
ollama pull gemma3:4b

# 2. Make script executable and run
chmod +x start.sh
./start.sh
```

### Manual Start (Development)

**Backend:**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 5000
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

Then open: **http://127.0.0.1:5173/journal**

## Features

### Implemented
- **Private, Local-First** — SQLite in `LOCALAPPDATA/InkWell`, zero external network calls
- **Gentle AI Companion** — Streams reflections via SSE, asks one open question
- **Recurring Theme Detection** — Keyword-based (work, relationships, stress, sleep, health, money, etc.)
- **Journal UX** — Day grouping (Today/Yesterday/Date), empty state with starters, draft autosave
- **Edit/Delete** — Inline editing, confirmation modals
- **Search** — Filter entries + replies with hidden count
- **Markdown Export** — One-click download
- **Crisis Resources** — India: KIRAN 1800-599-0019 (24/7), iCall +91 9152987821, Vandrevala Foundation +91 9999666555
- **Security** — nonce-based CSP on the app (SvelteKit) and per-request CSP nonces on the fallback pages, CSRF protection, security headers on both
- **Dark/Light Mode** — Persisted, respects system preference
- **Accessibility** — Semantic HTML, ARIA, keyboard navigation, reduced motion
- **Model Picker & Health Check** — List and pull Ollama models in settings (`GET /api/models`, `POST /api/models/pull`); backend health at `GET /api/health`
- **Tests & CI** — pytest (backend), Vitest unit/component and Playwright E2E (frontend), GitHub Actions: backend pytest · frontend lint/typecheck/unit/build/E2E (`.github/workflows/ci.yml`)

### Roadmap
- [x] Git repo, dependencies declared in `backend/pyproject.toml`, CI/CD
- [x] Model health check and model picker
- [x] Frontend unit tests (Vitest) and E2E tests (Playwright)
- [x] Prebuilt CSS + CSP tightening (Tailwind compiles via `@tailwind` directives in `app.css`; nonce-based CSP on the app and on the fallback pages)
- [x] Quality audit

## Project Structure

```
inkwell/
├── backend/                    # FastAPI + SQLModel
│   ├── app/
│   │   ├── main.py            # App factory, routes, SSE streaming
│   │   ├── models.py          # SQLModel models (Message, Theme)
│   │   ├── ai.py              # Ollama client, SYSTEM_PROMPT, streaming
│   │   ├── memory.py          # Keyword-based theme detection
│   │   ├── export.py          # Markdown export
│   │   ├── security.py        # CSP, CSRF, security headers
│   │   ├── config.py          # Pydantic Settings
│   │   ├── database.py        # Engine, session, migrations
│   │   └── templates/         # Jinja2 fallback UI (no-Node mode; the real app is ../frontend)
│   ├── tests/                 # pytest tests
│   ├── pyproject.toml
│   └── requirements*.txt
├── frontend/                   # SvelteKit + Tailwind
│   ├── src/
│   │   ├── routes/
│   │   │   ├── landing/       # Landing page with starters
│   │   │   └── journal/       # Main journal page
│   │   ├── lib/
│   │   │   ├── components/    # MessageList, Composer, Modals, etc.
│   │   │   └── stores/        # Svelte 5 runes stores
│   │   ├── app.css            # Design tokens + components
│   │   └── app.html
│   ├── static/
│   │   ├── fonts/             # Newsreader, Karla (woff2)
│   │   └── logos/             # SVG brand assets
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── svelte.config.js
├── start.ps1                  # Windows launcher
├── start.sh                   # Linux/macOS launcher
└── README.md
```

## Configuration

### Backend (`.env`)

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_MODEL` | `gemma3:4b` | Which local model generates replies |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Ollama server address |
| `DATABASE_URL` | auto: `%LOCALAPPDATA%/InkWell/inkwell.db` (Windows) or `~/.local/share/InkWell/inkwell.db` (else) | Journal database location |
| `MAX_HISTORY_MESSAGES` | `40` | Messages sent to model for context |
| `THEME_THRESHOLD` | `2` | Minimum occurrences for recurring theme |

### Frontend

Configure proxy in `vite.config.ts` — points to backend at `http://127.0.0.1:5000`.

## AI System Prompt

The companion follows these guidelines:
- Reflect back what you heard in 2–4 short sentences
- Ask exactly **one** open-ended question
- No advice unless explicitly asked
- No forced positivity or reframing
- Not a therapist — can be wrong
- Crisis-aware with resources

## Testing

**Backend:**
```bash
cd backend
pytest -q
```

**Frontend:**
```bash
cd frontend
npm run check      # TypeScript + Svelte check
npm run lint       # ESLint
npm run test:unit  # Vitest unit/component tests
npm run test:e2e   # Playwright E2E — launches a stub Ollama, the backend (isolated throwaway DB) and the dev server
```

## Privacy

- **No accounts** — no authentication, no user tracking
- **No cloud** — database never leaves your machine
- **No telemetry** — no analytics, no error reporting
- **Local LLM** — Ollama runs on `127.0.0.1:11434`, no API keys
- **Export = Backup** — Markdown export is your portable backup

## License

MIT — Free for personal use. Fork it, audit it, make it yours.

---

*InkWell — A companion, not a therapist. It can be wrong.*