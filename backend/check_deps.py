"""Verify backend dependencies import and the created_at regression is fixed."""
from datetime import datetime, timezone

import fastapi
import sqlmodel
import ollama
import sse_starlette
from pydantic import ValidationError

from app.models import Message, MessageRead

print("imports OK: fastapi", fastapi.__version__)

# Regression check: ORM rows carry datetime; MessageRead must accept it.
msg = Message(role="user", content="hello", created_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
msg.id = 1
try:
    read = MessageRead.model_validate(msg)
    print("MessageRead OK:", read.model_dump(mode="json"))
except ValidationError as e:
    print("MessageRead FAILED:", e)
    raise SystemExit(1)

print("deps OK")
