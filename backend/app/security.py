"""Security utilities: CSP nonces, headers, CSRF protection."""
import secrets
from typing import Optional
from urllib.parse import urlsplit
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from app.config import get_settings


def generate_nonce(length: int = 32) -> str:
    """Generate a cryptographically secure nonce for CSP."""
    return secrets.token_urlsafe(length)[:length]


class CSPMiddleware(BaseHTTPMiddleware):
    """Middleware to add Content Security Policy with per-request nonce."""

    def __init__(self, app, nonce_length: int = 32):
        super().__init__(app)
        self.nonce_length = nonce_length

    async def dispatch(self, request: Request, call_next):
        nonce = generate_nonce(self.nonce_length)
        request.state.csp_nonce = nonce

        response = await call_next(request)

        # Build CSP header
        csp_parts = [
            "default-src 'self'",
            f"script-src 'self' 'nonce-{nonce}'",
            f"style-src 'self' 'nonce-{nonce}'",
            "img-src 'self' data:",
            "font-src 'self' data:",
            "connect-src 'self'",  # Ollama is proxied through the backend
            "object-src 'none'",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ]
        response.headers["Content-Security-Policy"] = "; ".join(csp_parts)

        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        # HSTS - only in production (HTTPS)
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains; preload"

        return response


class CSRFMiddleware(BaseHTTPMiddleware):
    """Middleware to validate Origin/Referer for state-changing requests."""

    def __init__(self, app, allowed_origins: list[str]):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)

    async def dispatch(self, request: Request, call_next):
        # Only check mutating methods
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")

            # Allow if no origin/referer (e.g., direct API calls, curl)
            # But require same-origin for browser requests
            if origin:
                if origin not in self.allowed_origins:
                    return Response(
                        content="CSRF: Invalid origin",
                        status_code=403,
                        headers={"Content-Type": "text/plain"},
                    )
            elif referer:
                # Check referer origin matches allowed.
                # Malformed referers (e.g. "about:blank") fail closed.
                try:
                    parts = urlsplit(referer)
                    referer_origin = f"{parts.scheme}://{parts.netloc}"
                except ValueError:
                    referer_origin = ""
                if referer_origin not in self.allowed_origins:
                    return Response(
                        content="CSRF: Invalid referer",
                        status_code=403,
                        headers={"Content-Type": "text/plain"},
                    )

        return await call_next(request)


def get_csp_nonce(request: Request) -> str:
    """Get CSP nonce from request state.

    Raises if the CSP middleware did not run: a freshly generated nonce
    would never match the header, silently blocking all nonce'd scripts.
    """
    nonce = getattr(request.state, "csp_nonce", None)
    if nonce is None:
        raise RuntimeError(
            "No CSP nonce on request - CSPMiddleware did not run for this request"
        )
    return nonce
