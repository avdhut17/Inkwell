"""Pytest configuration and fixtures for InkWell backend tests."""
import os
os.environ["TESTING"] = "1"

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, AsyncEngine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.main import app
from app.main import get_db
from app.models import Message
from app.ai import OllamaClient


@pytest.fixture(scope="function")
def test_engine() -> AsyncEngine:
    """Create a fresh in-memory async database for each test."""
    # Use sqlite+aiosqlite for async
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        connect_args={"check_same_thread": False},
    )
    return engine


@pytest.fixture
async def db_session(test_engine):
    """Create a fresh async database session for each test."""
    async with test_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    async_session_maker = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session_maker() as session:
        yield session


@pytest.fixture
def client(db_session):
    """Create test client with overridden database session."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def mock_ollama_client():
    """Create a mocked Ollama client."""
    client = MagicMock(spec=OllamaClient)
    client.health_check = AsyncMock(return_value=True)
    client.stream_reply = AsyncMock()
    return client


@pytest.fixture
def mock_ollama():
    """Mock the ollama AsyncClient used inside OllamaClient."""
    with patch("app.ai.ollama.AsyncClient") as mock:
        yield mock


@pytest.fixture
def mock_semantic_memory():
    """Mock the semantic memory to avoid Ollama calls during tests."""
    with patch("app.main.get_semantic_memory") as mock:
        mock_memory = AsyncMock()
        mock_memory.index_messages = AsyncMock(return_value=0)
        mock_memory.find_relevant = AsyncMock(return_value=[])
        mock_memory.index_message = AsyncMock(return_value=True)
        mock.return_value = mock_memory
        yield mock_memory


@pytest.fixture
async def sample_messages(db_session):
    """Create sample messages for testing."""
    messages = [
        Message(role="user", content="I've been feeling overwhelmed at work lately."),
        Message(role="assistant", content="It sounds like work has been heavy on your mind. What's been the hardest part?", reply_to_id=1),
        Message(role="user", content="Just the constant deadlines and meetings."),
        Message(role="user", content="I'm also worried about my relationship."),
    ]
    for msg in messages:
        db_session.add(msg)
    await db_session.commit()
    for msg in messages:
        await db_session.refresh(msg)
    return messages


# SSE parsing helper
class SSEParser:
    """Parse Server-Sent Events from test response."""

    def __init__(self):
        self.events = []
        self.data = []

    def parse(self, content: str):
        """Parse SSE content."""
        lines = content.strip().split('\n')
        current_event = None
        current_data = []

        for line in lines:
            if line.startswith('event: '):
                current_event = line[7:].strip()
            elif line.startswith('data: '):
                current_data.append(line[6:])
            elif line == '' and (current_event or current_data):
                self.events.append({
                    'event': current_event or 'message',
                    'data': '\n'.join(current_data)
                })
                self.data.extend(current_data)
                current_event = None
                current_data = []

        return self.events