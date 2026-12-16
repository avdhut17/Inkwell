## Description

Brief summary of changes. Link related issue: fixes #XXX

## Type of Change

- [ ] Bug fix (non-breaking change fixing an issue)
- [ ] New feature (non-breaking change adding functionality)
- [ ] Breaking change (fix/feature that changes existing behavior)
- [ ] Documentation update
- [ ] Refactor (no functional change)
- [ ] Security fix

## Testing

- [ ] Backend tests pass (`cd backend && pytest`)
- [ ] Frontend lint passes (`cd frontend && npm run lint`)
- [ ] Frontend type-check passes (`cd frontend && npm run check`)
- [ ] Frontend build passes (`cd frontend && npm run build`)
- [ ] Manual testing done (describe below)

### Manual Test Steps

1.
2.
3.

## Security Checklist

- [ ] No secrets in code or commit history
- [ ] Input validation on all new endpoints
- [ ] SQL injection prevention (parameterized queries / SQLModel)
- [ ] XSS prevention (no `{@html}` in Svelte, CSP nonces)
- [ ] CSRF protection (Origin/Referer on mutating endpoints)
- [ ] Rate limiting on new expensive endpoints
- [ ] No new attack surface without review

## Screenshots (if UI changes)

| Before | After |
|--------|-------|
|        |       |

## Checklist

- [ ] Code follows project style (ruff/prettier)
- [ ] Self-review completed
- [ ] Comments added for complex logic
- [ ] Documentation updated (README, API docs, comments)
- [ ] No commented-out code left behind
- [ ] Commit messages are clear and atomic