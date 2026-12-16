# Contributing to InkWell

Thank you for your interest in contributing! InkWell is a private, local-first journaling companion. All contributions should align with the project's mission: **quiet, private, non-optimizing**.

---

## Getting Started

### Prerequisites

- **Python 3.11+** (backend)
- **Node.js 20+** (frontend)
- **Ollama** running locally (`ollama serve`)

### Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e .
cp .env.example .env  # adjust DATABASE_URL, OLLAMA_HOST if needed
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

---

## Development Workflow

1. **Fork** the repo and create a branch: `git checkout -b feat/your-feature`
2. **Make changes** — follow the style guides below
3. **Test locally**:
   ```bash
   # Backend
   cd backend && pytest
   
   # Frontend
   cd frontend && npm run lint && npm run build
   ```
4. **Commit** with clear messages: `git commit -m "feat: add search highlight"`
5. **Push** and open a **Pull Request**

---

## Code Style

### Backend (Python)
- **Formatter**: `ruff format` (line length 100)
- **Linter**: `ruff check`
- **Types**: `pyright` (strict)
- **Tests**: `pytest -v`

### Frontend (Svelte/TypeScript)
- **Formatter**: `prettier` (via `npm run format`)
- **Linter**: `eslint` (via `npm run lint`)
- **Types**: `svelte-check` (via `npm run check`)
- **Tests**: `npm run test` (if available)

---

## Pull Request Guidelines

- **One feature/fix per PR**
- **Update docs** if behavior changes (README, API docs, comments)
- **Add tests** for new functionality
- **No secrets** in code or commit history
- **Security first** — all changes reviewed for:
  - Input validation
  - SQL injection prevention
  - XSS/CSRF protection
  - Rate limiting on new endpoints

---

## Project Principles

When proposing changes, consider:

| Principle | What it means |
|-----------|---------------|
| **Quiet** | No notifications, badges, gamification, "engagement" hooks |
| **Private** | Local-first, no telemetry, no cloud sync, no accounts |
| **Literary** | Serif type, paper metaphors, thoughtful copy |
| **Non-optimizing** | Not a productivity tool; no streaks, stats, goals |
| **Gentle** | One question, no unsolicited advice |
| **Honest** | "A companion, not a therapist. It can be wrong." |

---

## Reporting Issues

- **Security**: Email `fulariavdhut011@gmail.com` (do not open public issue)
- **Bugs**: Use GitHub Issues with steps to reproduce
- **Features**: Discuss in Issues first — scope creep is real

---

## Code of Conduct

All participants are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md) (Contributor Covenant v2.1).

---

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).