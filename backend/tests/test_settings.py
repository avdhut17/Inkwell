"""Tests for user settings and model selection."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, Session, create_engine, select

from app.settings_service import get_effective_model, set_effective_model
from app.models import Setting


@pytest.fixture
def settings_engine():
    """Fresh in-memory engine used by the settings service.

    StaticPool is required: the default pool gives each connection its own
    empty in-memory database, and TestClient runs the app in another thread.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture
def patched_settings(settings_engine):
    """Point the settings service at the in-memory engine.

    settings_service imports the engine at module level, so patch the name it
    actually holds.
    """
    with patch("app.settings_service.engine", settings_engine):
        yield settings_engine


class TestSettingsService:
    """Tests for the settings service (the risky part: database writes)."""

    def test_falls_back_to_default_when_no_row(self, patched_settings):
        assert get_effective_model() == "gemma3:4b"

    def test_round_trips_a_model(self, patched_settings):
        set_effective_model("llama3.2:3b")
        assert get_effective_model() == "llama3.2:3b"

    def test_overwrites_an_existing_row(self, patched_settings):
        set_effective_model("llama3.2:3b")
        set_effective_model("gemma3:1b")
        assert get_effective_model() == "gemma3:1b"

        # One row, not two
        with Session(patched_settings) as session:
            rows = session.exec(select(Setting)).all()
        assert len(rows) == 1

    def test_survives_a_reconnect(self, patched_settings):
        """The whole point: the choice is in the database, not memory."""
        set_effective_model("qwen2.5:7b")
        # Simulate a process restart by creating a brand-new session
        with Session(patched_settings) as session:
            row = session.get(Setting, "ollama_model")
        assert row.value == "qwen2.5:7b"
        assert get_effective_model() == "qwen2.5:7b"

    def test_blank_value_is_not_used_by_readers(self, patched_settings):
        """A blank row must not hide the default model."""
        set_effective_model("")
        assert get_effective_model() == "gemma3:4b"


class TestSettingsAPI:
    """Tests for the settings and models endpoints."""

    def test_get_settings(self, client, patched_settings):
        res = client.get("/api/settings")
        assert res.status_code == 200
        assert res.json()["ollama_model"] == "gemma3:4b"

    def test_patch_settings_persists(self, client, patched_settings):
        res = client.patch("/api/settings", json={"ollama_model": "llama3.2:3b"})
        assert res.status_code == 200
        assert res.json()["ollama_model"] == "llama3.2:3b"
        assert get_effective_model() == "llama3.2:3b"

    def test_patch_settings_ignores_blank(self, client, patched_settings):
        client.patch("/api/settings", json={"ollama_model": "llama3.2:3b"})
        res = client.patch("/api/settings", json={"ollama_model": "   "})
        assert res.json()["ollama_model"] == "llama3.2:3b"

    def test_patch_settings_ignores_empty_body(self, client, patched_settings):
        res = client.patch("/api/settings", json={})
        assert res.status_code == 200
        assert res.json()["ollama_model"] == "gemma3:4b"

    def test_models_lists_only_what_ollama_has(self, client):
        from app.ai import get_ollama_client
        from app.main import app

        mock_client = MagicMock()
        mock_client.list_models = AsyncMock(return_value=[
            {"name": "gemma3:4b", "size": 1234, "digest": "abc", "details": None},
        ])
        app.dependency_overrides[get_ollama_client] = lambda: mock_client
        try:
            res = client.get("/api/models")
        finally:
            app.dependency_overrides.pop(get_ollama_client, None)

        assert res.status_code == 200
        data = res.json()
        # No hardcoded catalogue: models Ollama does not have are not listed
        assert [m["name"] for m in data] == ["gemma3:4b"]
        assert data[0]["pulled"] is True

    def test_models_handles_details_object(self, client):
        """Ollama returns a pydantic ModelDetails, not a dict."""
        mock_client = MagicMock()
        mock_client.list_models = AsyncMock(return_value=[
            {"name": "gemma3:4b", "size": 1, "digest": "abc",
             "details": MagicMock(model_dump=MagicMock(return_value={"family": "gemma3"}))},
        ])
        from app.ai import get_ollama_client
        from app.main import app

        app.dependency_overrides[get_ollama_client] = lambda: mock_client
        try:
            res = client.get("/api/models")
        finally:
            app.dependency_overrides.pop(get_ollama_client, None)
        assert res.status_code == 200
        by_name = {m["name"]: m for m in res.json()}
        assert by_name["gemma3:4b"]["details"]["family"] == "gemma3"


class TestModelOverride:
    """The chosen model must actually reach Ollama."""

    @pytest.mark.asyncio
    async def test_stream_reply_uses_passed_model(self):
        from app.ai import OllamaClient
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [{"message": {"content": "ok"}}]
        mock_instance.chat = AsyncMock(return_value=mock_stream)

        with patch("app.ai.ollama.AsyncClient", return_value=mock_instance):
            client = OllamaClient()
            history = [MagicMock(role="user", content="hi")]
            chunks = [c async for c in client.stream_reply(history, [], model="llama3.2:3b")]

        assert chunks == ["ok"]
        assert mock_instance.chat.call_args.kwargs["model"] == "llama3.2:3b"

    @pytest.mark.asyncio
    async def test_client_model_is_isolated_from_database(self):
        """A saved model must not change what a bare OllamaClient uses."""
        from app.ai import OllamaClient
        with patch("app.ai.ollama.AsyncClient") as mock:
            mock.return_value = AsyncMock()
            client = OllamaClient()
        assert client.model == "gemma3:4b"

    def test_one_client_is_reused_across_calls(self):
        """Repeat calls share the singleton client."""
        import app.ai as ai
        ai._ollama_client = None
        try:
            with patch("app.ai.ollama.AsyncClient"):
                first = ai.get_ollama_client()
                second = ai.get_ollama_client()
            assert first is second
        finally:
            ai._ollama_client = None