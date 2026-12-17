"""InkWell FastAPI application - main entry point."""
import logging
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional, AsyncGenerator
from fastapi import FastAPI, Request, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlmodel import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sse_starlette.sse import EventSourceResponse

from app.config import get_settings, Settings
from app.settings_service import get_effective_model, set_effective_model
from app.database import init_db, AsyncSessionLocal
from app.models import Message, MessageCreate, MessageRead, MessageUpdate, Theme, Setting, Feedback, FeedbackCreate
from app.ai import OllamaClient, OllamaError, get_ollama_client
from pydantic import BaseModel
from app.memory import detect_themes, get_theme_keywords_for_prompt
from app.memory_semantic import get_semantic_memory
from app.export import export_to_markdown
from app.security import CSPMiddleware, CSRFMiddleware, get_csp_nonce


logger = logging.getLogger(__name__)

settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory rate limiter."""

    def __init__(self, app, requests_per_window: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.requests_per_window = requests_per_window
        self.window_seconds = window_seconds
        self.requests: defaultdict[str, list[float]] = defaultdict(list)
        # Disable rate limiting in debug/test mode
        self.disabled = os.environ.get("DEBUG", "").lower() in ("1", "true", "yes") or \
                       os.environ.get("TESTING", "").lower() in ("1", "true", "yes")

    def _get_client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting in debug/test mode
        if self.disabled:
            return await call_next(request)

        # Skip rate limiting for health checks and static files
        if request.url.path in ("/api/health", "/static") or request.url.path.startswith("/static/"):
            return await call_next(request)

        client_ip = self._get_client_ip(request)
        now = time.time()
        window_start = now - self.window_seconds

        # Clean old requests
        self.requests[client_ip] = [ts for ts in self.requests[client_ip] if ts > window_start]

        # Stricter limits for expensive endpoints
        if request.url.path.startswith("/api/messages/") and request.method in ("POST", "PATCH"):
            # Stream and retry endpoints - very strict
            if "/stream" in request.url.path or "/retry" in request.url.path:
                limit = 5  # 5 per minute
            else:
                limit = 30  # 30 per minute for other message mutations
        else:
            limit = self.requests_per_window

        if len(self.requests[client_ip]) >= limit:
            return Response(
                content="Rate limit exceeded. Please slow down.",
                status_code=429,
                headers={"Content-Type": "text/plain", "Retry-After": str(self.window_seconds)},
            )

        self.requests[client_ip].append(now)
        return await call_next(request)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create the database tables before the first request.

    Without this a fresh install (no inkwell.db yet) answers every /api call
    with 500, because SQLite happily accepts queries against missing tables
    only after create_all has run.
    """
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.debug else None,
    lifespan=lifespan,
)

# Security middleware (order matters: CSP first, then CSRF)
app.add_middleware(CSPMiddleware, nonce_length=settings.csp_nonce_length)
app.add_middleware(CSRFMiddleware, allowed_origins=settings.cors_origins)

# Rate limiting middleware (after security, before CORS)
app.add_middleware(RateLimitMiddleware, requests_per_window=100, window_seconds=60)

# CORS middleware (after CSRF, before compression)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Compression middleware (after security headers)
app.add_middleware(GZipMiddleware, minimum_size=500)

# Templates for server-rendered pages
templates = Jinja2Templates(directory="app/templates")

# Static files for server-rendered templates
app.mount("/static", StaticFiles(directory="app/static"), name="static")


def _roman(num: int) -> str:
    """Render an integer as a Roman numeral (used by index.html)."""
    values = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
        (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
        (5, "V"), (4, "IV"), (1, "I"),
    ]
    out = []
    for value, symbol in values:
        while num >= value:
            out.append(symbol)
            num -= value
    return "".join(out)


templates.env.filters["roman"] = _roman


# Dependency for database session (can be overridden in tests)
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session. Overridden in tests with sync session."""
    async with AsyncSessionLocal() as session:
        yield session


async def _save_reply(db: AsyncSession, message_id: int, content: str) -> Message:
    """Persist an assistant reply for a user message.

    The unique index on reply_to_id is the real guard against two concurrent
    replies; this turns that into a 409 instead of a 500.
    """
    ai_msg = Message(
        role="assistant",
        content=content.strip(),
        reply_to_id=message_id,
    )
    db.add(ai_msg)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Message already has a reply. Delete it first to retry.")
    await db.refresh(ai_msg)
    return ai_msg


# ==================== API Routes ====================


@app.get("/api/health")
async def health_check(client: OllamaClient = Depends(get_ollama_client)):
    """Health check endpoint."""
    current_model = get_effective_model()
    ollama_ok = await client.health_check(model=current_model)
    return {
        "status": "ok" if ollama_ok else "degraded",
        "ollama": "connected" if ollama_ok else "disconnected",
        "model": current_model,
    }


@app.get("/api/messages", response_model=list[MessageRead])
async def list_messages(
    q: Optional[str] = Query(None, description="Search query"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List messages with optional search.

    Returns messages in descending order (newest first) to support
    consistent pagination where older pages are prepended.
    """
    query = select(Message).order_by(Message.created_at.desc())

    if q:
        # Escape LIKE wildcards so searching for "100%" or "a_b" matches literally
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        query = query.where(Message.content.ilike(f"%{escaped}%", escape="\\"))

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    messages = result.scalars().all()

    # Return in descending order (newest first) for consistent pagination
    return [MessageRead.model_validate(m) for m in messages]


@app.post("/api/messages", response_model=MessageRead, status_code=201)
async def create_message(
    message: MessageCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new message (user entry)."""
    # Assistant messages are created server-side (retry/stream) only;
    # clients can only write journal entries.
    if message.role != "user":
        raise HTTPException(400, "Role must be 'user'")

    if not message.content.strip():
        raise HTTPException(400, "Content cannot be empty")

    db_msg = Message(
        role=message.role,
        content=message.content.strip(),
    )
    db.add(db_msg)
    await db.commit()
    await db.refresh(db_msg)
    return MessageRead.model_validate(db_msg)


@app.get("/api/messages/{message_id}", response_model=MessageRead)
async def get_message(message_id: int, db: AsyncSession = Depends(get_db)):
    """Get a single message by ID."""
    msg = await db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, "Message not found")
    return MessageRead.model_validate(msg)


@app.patch("/api/messages/{message_id}", response_model=MessageRead)
async def update_message(
    message_id: int,
    update: MessageUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a message (edit entry). Only user messages can be edited.

    When a user entry is edited, its linked AI reflection is invalidated
    (deleted) because it was generated from the previous version of the entry.
    The user can regenerate a fresh reflection if desired.
    """
    msg = await db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, "Message not found")

    if msg.role != "user":
        raise HTTPException(403, "Only user messages can be edited")

    if not update.content.strip():
        raise HTTPException(400, "Content cannot be empty")

    # Invalidate (delete) any existing AI reply linked to this entry
    # because the reflection is now stale relative to the updated content
    result = await db.execute(
        select(Message).where(Message.reply_to_id == message_id)
    )
    existing_reply = result.scalars().first()
    if existing_reply:
        await db.delete(existing_reply)

    msg.content = update.content.strip()
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return MessageRead.model_validate(msg)


@app.delete("/api/messages/{message_id}", status_code=204)
async def delete_message(message_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a message and its replies."""
    msg = await db.get(Message, message_id)
    if not msg:
        raise HTTPException(404, "Message not found")

    # Delete replies first (cascade)
    await db.execute(delete(Message).where(Message.reply_to_id == message_id))
    await db.delete(msg)
    await db.commit()


@app.post("/api/messages/{message_id}/retry", response_model=MessageRead, status_code=201)
async def retry_message(message_id: int, db: AsyncSession = Depends(get_db), client: OllamaClient = Depends(get_ollama_client)):
    """Retry generating a reply for a user message."""
    user_msg = await db.get(Message, message_id)
    if not user_msg:
        raise HTTPException(404, "Message not found")
    if user_msg.role != "user":
        raise HTTPException(400, "Can only retry user messages")

    # Check if already has a reply
    result = await db.execute(
        select(Message).where(Message.reply_to_id == message_id)
    )
    existing_reply = result.scalars().first()
    if existing_reply:
        raise HTTPException(409, "Message already has a reply. Delete it first to retry.")

    # Get recent history for context (newest first - _build_messages reverses
    # it into chronological order for the model)
    result = await db.execute(
        select(Message)
        .where(Message.id <= message_id)
        .order_by(Message.created_at.desc())
        .limit(settings.max_history_messages)
    )
    history = result.scalars().all()

    # Find semantically relevant past entries for context
    semantic_memory = get_semantic_memory()
    await semantic_memory.index_messages(history)  # Ensure current history is indexed
    relevant = await semantic_memory.find_relevant(user_msg.content, exclude_id=message_id)

    # Build enhanced history with relevant past entries
    relevant_msgs = []
    for msg_id, score in relevant:
        msg = await db.get(Message, msg_id)
        if msg and msg.role == "user":
            relevant_msgs.append(msg)

    # Sort relevant messages by created_at descending (newest first) to match
    # the order of the recent history query. The Ollama client's _build_messages
    # will reverse the combined history, so the model sees:
    # relevant (oldest first) -> recent history (oldest first) = correct chronological
    relevant_msgs.sort(key=lambda m: m.created_at, reverse=True)

    # Combine: recent history (newest first) + relevant messages (newest first)
    # _build_messages reverses this, so model sees: relevant (oldest) -> recent (oldest)
    combined_history = history + relevant_msgs

    # Detect themes
    result = await db.execute(select(Message).where(Message.role == "user"))
    all_user_msgs = result.scalars().all()
    themes = detect_themes(all_user_msgs)
    theme_keywords = get_theme_keywords_for_prompt(themes)

    # Collect the full response first, then save. If Ollama fails, no reply is
    # saved - the user can retry once Ollama is back.
    current_model = get_effective_model()
    collected = ""
    try:
        async for chunk in client.stream_reply(combined_history, theme_keywords, model=current_model):
            collected += chunk
    except OllamaError as e:
        raise HTTPException(502, str(e))

    if not collected.strip():
        raise HTTPException(502, "The model returned an empty reply. Please try again.")

    # Save AI reply
    ai_msg = await _save_reply(db, message_id, collected)

    # Index the new user message for future semantic retrieval
    await semantic_memory.index_message(user_msg)

    return MessageRead.model_validate(ai_msg)


@app.post("/api/messages/{message_id}/stream")
async def stream_reply(message_id: int, db: AsyncSession = Depends(get_db), client: OllamaClient = Depends(get_ollama_client)):
    """Stream AI reply for a user message (SSE)."""
    user_msg = await db.get(Message, message_id)
    if not user_msg:
        raise HTTPException(404, "Message not found")
    if user_msg.role != "user":
        raise HTTPException(400, "Can only stream for user messages")

    # Check if already has a reply
    result = await db.execute(
        select(Message).where(Message.reply_to_id == message_id)
    )
    existing_reply = result.first()
    if existing_reply:
        raise HTTPException(409, "Message already has a reply")

    # Get recent history (newest first - _build_messages reverses it for the model)
    result = await db.execute(
        select(Message)
        .where(Message.id <= message_id)
        .order_by(Message.created_at.desc())
        .limit(settings.max_history_messages)
    )
    history = result.scalars().all()

    # Find semantically relevant past entries for context
    semantic_memory = get_semantic_memory()
    await semantic_memory.index_messages(history)  # Ensure current history is indexed
    relevant = await semantic_memory.find_relevant(user_msg.content, exclude_id=message_id)

    # Build enhanced history with relevant past entries
    relevant_msgs = []
    for msg_id, score in relevant:
        msg = await db.get(Message, msg_id)
        if msg and msg.role == "user":
            relevant_msgs.append(msg)

    # Sort relevant messages by created_at descending (newest first) to match
    # the order of the recent history query. The Ollama client's _build_messages
    # will reverse the combined history, so the model sees:
    # relevant (oldest first) -> recent history (oldest first) = correct chronological
    relevant_msgs.sort(key=lambda m: m.created_at, reverse=True)

    # Combine: recent history (newest first) + relevant messages (newest first)
    # _build_messages reverses this, so model sees: relevant (oldest) -> recent (oldest)
    combined_history = history + relevant_msgs

    # Detect themes
    result = await db.execute(select(Message).where(Message.role == "user"))
    all_user_msgs = result.scalars().all()
    themes = detect_themes(all_user_msgs)
    theme_keywords = get_theme_keywords_for_prompt(themes)

    current_model = get_effective_model()

    async def event_generator():
        full_response = ""
        try:
            async for chunk in client.stream_reply(combined_history, theme_keywords, model=current_model):
                full_response += chunk
                yield {"data": chunk}
        except OllamaError as e:
            # No reply is saved; the client shows the reason and can retry.
            yield {"data": str(e), "event": "error"}
            return
        except Exception:
            logger.exception("Unexpected error while streaming reply for message %d", message_id)
            yield {"data": "Something went wrong while writing the reply. Please try again.", "event": "error"}
            return

        if not full_response.strip():
            yield {"data": "The model returned an empty reply. Please try again.", "event": "error"}
            return

        # Save the complete reply. A duplicate (concurrent stream for the same
        # entry) loses the race here; the client reloads and picks up the
        # saved copy, so just end the stream cleanly.
        try:
            await _save_reply(db, message_id, full_response)
        except HTTPException:
            logger.info("Reply for message %d already exists; skipping save", message_id)
        except Exception:
            logger.exception("Failed to save reply for message %d", message_id)
            yield {"data": "The reply could not be saved. Please try again.", "event": "error"}
            return

        # Index the new user message for future semantic retrieval
        await semantic_memory.index_message(user_msg)

        yield {"data": "[DONE]", "event": "done"}

    return EventSourceResponse(event_generator())


@app.get("/api/themes", response_model=list[Theme])
async def get_themes(db: AsyncSession = Depends(get_db)):
    """Get detected recurring themes."""
    result = await db.execute(select(Message).where(Message.role == "user"))
    user_msgs = result.scalars().all()
    themes = detect_themes(user_msgs)
    return [Theme(**t) for t in themes]


@app.get("/api/export")
async def export_journal(db: AsyncSession = Depends(get_db)):
    """Export journal as Markdown file."""
    result = await db.execute(select(Message).order_by(Message.created_at))
    messages = result.scalars().all()
    markdown = export_to_markdown(messages)

    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="inkwell-journal-{datetime.now().strftime("%Y-%m-%d")}.md"'
        },
    )


@app.post("/api/feedback", status_code=201)
async def create_feedback(feedback: FeedbackCreate, db: AsyncSession = Depends(get_db)):
    """Submit feedback (👍/👎) on an AI reflection."""
    # Verify the message exists and is an assistant message
    msg = await db.get(Message, feedback.message_id)
    if not msg:
        raise HTTPException(404, "Message not found")
    if msg.role != "assistant":
        raise HTTPException(400, "Feedback can only be given on AI reflections")

    fb = Feedback(message_id=feedback.message_id, helpful=feedback.helpful)
    db.add(fb)
    await db.commit()
    return {"ok": True}


# ==================== Frontend Routes ====================


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    """Landing page with starters."""
    nonce = get_csp_nonce(request)
    return templates.TemplateResponse(
        request,
        "landing.html",
        {"csp_nonce": nonce, "starters": STARTERS},
    )


@app.get("/journal", response_class=HTMLResponse)
async def journal_page(request: Request):
    """Main journal page."""
    nonce = get_csp_nonce(request)
    return templates.TemplateResponse(
        request,
        "index.html",
        {"csp_nonce": nonce},
    )


# ==================== Settings & Models API ====================


class ModelInfo(BaseModel):
    """Ollama model information."""
    name: str
    size: int
    digest: str
    details: dict | None = None
    pulled: bool = True

    @classmethod
    def from_ollama(cls, name: str, model_data: dict, pulled: bool) -> "ModelInfo":
        """Create ModelInfo from Ollama model data."""
        details = model_data.get("details")
        # Convert ModelDetails object to dict if needed
        if details is not None and not isinstance(details, dict):
            try:
                details = details.model_dump() if hasattr(details, 'model_dump') else dict(details)
            except Exception:
                details = None
        return cls(
            name=name,
            size=model_data.get("size", 0),
            digest=model_data.get("digest", ""),
            details=details,
            pulled=pulled,
        )


class SettingsRead(BaseModel):
    """Current user settings."""
    ollama_model: str


class SettingsUpdate(BaseModel):
    """Settings update request."""
    ollama_model: str | None = None


class PullModelRequest(BaseModel):
    """Model pull request."""
    model: str


@app.get("/api/models", response_model=list[ModelInfo])
async def list_models(client: OllamaClient = Depends(get_ollama_client)):
    """List models Ollama has locally.

    No hardcoded catalogue: it goes stale, and listing models Ollama does not
    have would mislead. The UI offers a free-text field to pull any model.
    """
    models = await client.list_models()

    return [
        ModelInfo.from_ollama(name=m.get("name", ""), model_data=m, pulled=True)
        for m in models
        if m.get("name")
    ]


@app.get("/api/settings", response_model=SettingsRead)
async def get_settings_api():
    """Get current user settings."""
    return SettingsRead(ollama_model=get_effective_model())


@app.patch("/api/settings", response_model=SettingsRead)
async def update_settings(update: SettingsUpdate):
    """Update user settings. The model does not have to be pulled yet."""
    if update.ollama_model and update.ollama_model.strip():
        set_effective_model(update.ollama_model.strip())

    return SettingsRead(ollama_model=get_effective_model())


@app.post("/api/models/pull")
async def pull_model(request: PullModelRequest, client: OllamaClient = Depends(get_ollama_client)):
    """Pull a model with SSE progress."""

    async def event_generator():
        try:
            async for status in client.pull_model(request.model):
                yield {"data": status}
            yield {"data": "[DONE]", "event": "done"}
        except Exception as e:
            yield {"data": f"Error: {str(e)}", "event": "error"}

    return EventSourceResponse(event_generator())


# Starters for landing page
STARTERS = [
    "What's been on your mind lately?",
    "Describe a moment this week that felt meaningful.",
    "What's something you're carrying right now?",
    "If today had a color, what would it be?",
    "What would you tell yourself a year ago?",
    "What's a question you've been avoiding?",
]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
