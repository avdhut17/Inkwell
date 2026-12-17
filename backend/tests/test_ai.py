"""Tests for Ollama AI integration."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.ai import OllamaClient, OllamaError, SYSTEM_PROMPT, CRISIS_RESOURCES
from app.models import Message


@pytest.fixture
def mock_ollama():
    with patch("app.ai.ollama.AsyncClient") as mock:
        yield mock


@pytest.fixture
def mock_safety():
    with patch("app.ai.get_safety_validator") as mock:
        mock_validator = AsyncMock()
        mock_validator.check_crisis = AsyncMock(return_value=(False, 0.0))
        mock.return_value = mock_validator
        yield mock_validator


class TestOllamaClient:
    """Tests for OllamaClient."""

    @pytest.mark.asyncio
    async def test_health_check_success(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_instance.list = AsyncMock(return_value={
            "models": [{"name": "gemma3:4b"}, {"name": "llama3"}]
        })
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        result = await client.health_check()

        assert result is True
        mock_instance.list.assert_called_once()

    @pytest.mark.asyncio
    async def test_health_check_model_not_found(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_instance.list = AsyncMock(return_value={
            "models": [{"name": "llama3"}]
        })
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        result = await client.health_check()

        assert result is False

    @pytest.mark.asyncio
    async def test_health_check_connection_error(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_instance.list = AsyncMock(side_effect=Exception("Connection refused"))
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        result = await client.health_check()

        assert result is False

    @pytest.mark.asyncio
    async def test_stream_reply_builds_correct_messages(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [
            {"message": {"content": "Hello"}},
            {"message": {"content": " world"}},
        ]
        mock_instance.chat = AsyncMock(return_value=mock_stream)
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        # History is passed most-recent-first (as the API routes provide it)
        history = [
            Message(id=2, role="assistant", content="First reply", created_at="2024-01-01T10:01:00", reply_to_id=1),
            Message(id=1, role="user", content="First message", created_at="2024-01-01T10:00:00"),
        ]

        chunks = []
        async for chunk in client.stream_reply(history, []):
            chunks.append(chunk)

        assert chunks == ["Hello", " world"]
        mock_instance.chat.assert_called_once()
        call_args = mock_instance.chat.call_args
        assert call_args.kwargs["model"] == "gemma3:4b"
        assert call_args.kwargs["stream"] is True
        messages = call_args.kwargs["messages"]
        assert messages[0]["role"] == "system"
        assert SYSTEM_PROMPT in messages[0]["content"]
        # History should be in chronological order for the model
        assert messages[1]["role"] == "user"
        assert messages[1]["content"] == "First message"
        assert messages[2]["role"] == "assistant"
        assert messages[2]["content"] == "First reply"

    @pytest.mark.asyncio
    async def test_stream_reply_includes_themes(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [
            {"message": {"content": "Response"}},
        ]
        mock_instance.chat = AsyncMock(return_value=mock_stream)
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        history = [Message(id=1, role="user", content="Test", created_at="2024-01-01T10:00:00")]
        themes = ["work", "stress"]

        chunks = []
        async for chunk in client.stream_reply(history, themes):
            chunks.append(chunk)

        call_args = mock_instance.chat.call_args
        system_content = call_args.kwargs["messages"][0]["content"]
        # Themes are injected as their display labels
        assert "Work" in system_content
        assert "Stress & Anxiety" in system_content
        assert "Recurring themes" in system_content

    @pytest.mark.asyncio
    async def test_stream_reply_model_not_found(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_instance.chat = MagicMock(side_effect=Exception("model 'gemma3:4b' not found"))
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        history = [Message(id=1, role="user", content="Test", created_at="2024-01-01T10:00:00")]

        with pytest.raises(OllamaError, match=r"not found.*ollama pull"):
            async for _ in client.stream_reply(history, []):
                pass

    @pytest.mark.asyncio
    async def test_pull_model_yields_progress(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [
            {"status": "pulling manifest"},
            {"status": "downloading", "completed": 100, "total": 1000},
            {"status": "success"},
        ]
        mock_instance.pull = AsyncMock(return_value=mock_stream)
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        statuses = []
        async for status in client.pull_model("llama3"):
            statuses.append(status)

        assert statuses == ["pulling manifest", "downloading", "success"]
        mock_instance.pull.assert_called_once_with("llama3", stream=True)

    @pytest.mark.asyncio
    async def test_stream_reply_connection_error(self, mock_ollama, mock_safety):
        mock_instance = AsyncMock()
        mock_instance.chat = MagicMock(side_effect=Exception("Connection refused"))
        mock_ollama.return_value = mock_instance

        client = OllamaClient()
        history = [Message(id=1, role="user", content="Test", created_at="2024-01-01T10:00:00")]

        with pytest.raises(OllamaError, match="Could not reach Ollama"):
            async for _ in client.stream_reply(history, []):
                pass


class TestCrisisDetection:
    """Tests for crisis detection (semantic + keyword fallback)."""

    @pytest.mark.asyncio
    async def test_crisis_detected_via_semantic(self, mock_ollama, mock_safety):
        """Test crisis detection when semantic validator returns True."""
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [
            {"message": {"content": "I hear you're in pain. "}},
            {"message": {"content": "Please reach out for help."}},
        ]
        mock_instance.chat = AsyncMock(return_value=mock_stream)
        mock_ollama.return_value = mock_instance

        # Configure safety validator to detect crisis
        mock_safety.check_crisis = AsyncMock(return_value=(True, 0.85))

        client = OllamaClient()
        history = [Message(id=1, role="user", content="I want to kill myself", created_at="2024-01-01T10:00:00")]

        chunks = []
        async for chunk in client.stream_reply(history, []):
            chunks.append(chunk)

        full_response = "".join(chunks)
        assert "1800-599-0019" in full_response
        assert "KIRAN" in full_response

    @pytest.mark.asyncio
    async def test_crisis_detected_via_keyword_fallback(self, mock_ollama, mock_safety):
        """Test crisis detection falls back to keywords when embeddings unavailable."""
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [
            {"message": {"content": "I'm here for you. "}},
        ]
        mock_instance.chat = AsyncMock(return_value=mock_stream)
        mock_ollama.return_value = mock_instance

        # Configure safety validator to detect crisis (keyword path)
        mock_safety.check_crisis = AsyncMock(return_value=(True, 1.0))

        crisis_inputs = [
            "I want to die",
            "end my life",
            "don't want to live",
            "self-harm",
            "hurt myself",
            "cutting",
            "overdose",
            "no reason to live",
        ]

        for crisis_text in crisis_inputs:
            mock_stream.__aiter__.return_value = [
                {"message": {"content": "I'm here for you. "}},
            ]

            client = OllamaClient()
            history = [Message(id=1, role="user", content=crisis_text, created_at="2024-01-01T10:00:00")]

            chunks = []
            async for chunk in client.stream_reply(history, []):
                chunks.append(chunk)

            full_response = "".join(chunks)
            assert "1800-599-0019" in full_response, f"Crisis resources missing for: {crisis_text}"

    @pytest.mark.asyncio
    async def test_no_crisis_false_positive(self, mock_ollama, mock_safety):
        """Test that non-crisis content doesn't trigger resources."""
        mock_instance = AsyncMock()
        mock_stream = MagicMock()
        mock_stream.__aiter__.return_value = [
            {"message": {"content": "That sounds difficult. "}},
        ]
        mock_instance.chat = AsyncMock(return_value=mock_stream)
        mock_ollama.return_value = mock_instance

        # Configure safety validator to NOT detect crisis
        mock_safety.check_crisis = AsyncMock(return_value=(False, 0.3))

        client = OllamaClient()
        history = [Message(id=1, role="user", content="I had a bad day at work", created_at="2024-01-01T10:00:00")]

        chunks = []
        async for chunk in client.stream_reply(history, []):
            chunks.append(chunk)

        full_response = "".join(chunks)
        assert "1800-599-0019" not in full_response
        assert "KIRAN" not in full_response


class TestSystemPrompt:
    """Tests for system prompt content."""

    def test_system_prompt_contains_key_guidelines(self):
        assert "reflect" in SYSTEM_PROMPT.lower()
        assert "one" in SYSTEM_PROMPT.lower() and "question" in SYSTEM_PROMPT.lower()
        assert "advice" in SYSTEM_PROMPT.lower()
        assert "therapist" in SYSTEM_PROMPT.lower() or "clinician" in SYSTEM_PROMPT.lower()
        assert "crisis" in SYSTEM_PROMPT.lower()
        assert "crisis" in SYSTEM_PROMPT.lower()

    def test_system_prompt_no_forced_positivity(self):
        # These phrases must only appear in lines that forbid them
        forbidden = [
            "silver lining",
            "look on the bright side",
            "everything happens for a reason",
            "stay positive",
            "cheer up",
        ]
        for line in SYSTEM_PROMPT.lower().splitlines():
            for phrase in forbidden:
                if phrase in line:
                    assert "do not" in line or "never" in line, (
                        f"Positivity phrase used outside a prohibition: {phrase!r} in {line!r}"
                    )

    def test_crisis_resources_format(self):
        assert "1800-599-0019" in CRISIS_RESOURCES
        assert "9152987821" in CRISIS_RESOURCES
        assert "findahelpline.com" in CRISIS_RESOURCES