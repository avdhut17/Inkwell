"""Security utilities: CSP nonces, headers, CSRF protection."""
import os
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
    """Middleware to validate Origin/Referer for state-changing requests.

    Requires either Origin or Referer header for all mutating requests.
    Requests missing both headers are rejected (defense against drive-by attacks).
    
    In test/debug mode, allows requests without Origin/Referer for compatibility
    with test clients that don't send these headers.
    """

    def __init__(self, app, allowed_origins: list[str]):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins)
        # Allow test clients (no Origin/Referer) in debug/test mode
        self.allow_no_origin = os.environ.get("DEBUG", "").lower() in ("1", "true", "yes") or \
                              os.environ.get("TESTING", "").lower() in ("1", "true", "yes")

    def _check_origin(self, origin: str) -> bool:
        """Check if origin is allowed."""
        return origin in self.allowed_origins

    def _check_referer(self, referer: str) -> bool:
        """Check if referer origin is allowed."""
        try:
            parts = urlsplit(referer)
            referer_origin = f"{parts.scheme}://{parts.netloc}"
            return referer_origin in self.allowed_origins
        except ValueError:
            return False

    async def dispatch(self, request: Request, call_next):
        # Only check mutating methods
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            origin = request.headers.get("origin")
            referer = request.headers.get("referer")

            # Require either Origin or Referer header for all mutating requests
            # This prevents drive-by attacks from pages that don't send Origin on GET
            # and from tools that strip headers
            if not origin and not referer:
                # Allow in test/debug mode for test client compatibility
                if not self.allow_no_origin:
                    return Response(
                        content="CSRF: Missing Origin and Referer headers",
                        status_code=403,
                        headers={"Content-Type": "text/plain"},
                    )

            # Validate origin if present
            if origin:
                if not self._check_origin(origin):
                    return Response(
                        content="CSRF: Invalid origin",
                        status_code=403,
                        headers={"Content-Type": "text/plain"},
                    )
            # Validate referer if present (and no origin)
            elif referer:
                if not self._check_referer(referer):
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
