# Security Policy

## Supported Versions

Only the latest release on `main` receives security updates.

| Version | Supported |
|---------|-----------|
| `main` (latest) | ✅ Yes |
| Older releases | ❌ No |

---

## Reporting a Vulnerability

**Do not open a public issue** for security vulnerabilities.

Email: **fulariavdhut011@gmail.com**

Include:
- Description of the vulnerability
- Steps to reproduce (minimal, safe)
- Affected component (backend endpoint, frontend, config, etc.)
- Potential impact
- Your suggested fix (if any)

---

## Response Timeline

| Phase | Target |
|-------|--------|
| Acknowledgment | 48 hours |
| Initial assessment | 1 week |
| Fix development | 2–4 weeks (depending on severity) |
| Public disclosure | After fix is released + 2 weeks |

---

## Disclosure Policy

- We follow **coordinated disclosure**
- Credit given to reporters (unless anonymity requested)
- CVE requested for significant vulnerabilities
- Advisory published in GitHub Security Advisories

---

## Security Architecture

InkWell is designed with these security principles:

### Local-First, No Auth
- Runs on `127.0.0.1` by default
- No user accounts, no sessions, no tokens
- Journal data never leaves your machine
- Ollama runs locally (no external API calls)

### Defense in Depth
| Layer | Protection |
|-------|------------|
| **Network** | Binds to `127.0.0.1` only (configurable, with warning) |
| **Transport** | HTTPS recommended for production; HSTS enabled |
| **CSP** | Strict per-request nonces, `object-src 'none'`, `frame-ancestors 'none'` |
| **CSRF** | Origin/Referer validation on all mutating endpoints |
| **Input** | Pydantic validation, 20KB body limit, SQLModel parameterized queries |
| **Rate Limit** | 100 req/min general, 5/min on AI generation endpoints |
| **Headers** | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `COOP`, `CORP` |
| **Database** | SQLite `PRAGMA foreign_keys=ON`, unique index prevents duplicate AI replies |

### Known Attack Surface
- `/api/messages/{id}/stream` — POST-only, triggers local Ollama inference
- `/api/messages` — creates journal entries (20KB limit)
- `/api/health` — leaks Ollama status/model name (intentional for monitoring)
- `/api/export` — returns Markdown (HTML-escaped)

---

## For Users

### Secure Configuration
```bash
# .env - keep these defaults unless you understand the risks
HOST=127.0.0.1          # NEVER use 0.0.0.0 on untrusted networks
DATABASE_URL=sqlite:///.../inkwell.db  # Local file, not shared
OLLAMA_HOST=http://127.0.0.1:11434     # Local Ollama only
```

### Do Not
- Expose port 5000 to LAN/Internet without auth
- Set `HOST=0.0.0.0` on shared networks
- Run with `DEBUG=true` in production
- Share your `inkwell.db` file

---

## Security Audit History

| Date | Scope | Findings |
|------|-------|----------|
| 2026-12-15 | Full API + middleware (attack lab) | 10 findings → all fixed in fb4d215 |
| 2026-12-16 | Frontend design review | 23 fixes → all done |

---

## Contact

Security questions: **fulariavdhut011@gmail.com**

PGP key available on request.