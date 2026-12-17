"""Tests for InkWell API routes."""
import pytest
from sqlmodel import Session, select
from app.models import Message


class TestHealthCheck:
    """Tests for health check endpoint."""

    def test_health_check(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "ollama" in data
        assert "model" in data


class TestMessages:
    """Tests for message CRUD operations."""

    def test_create_user_message(self, client, db_session: Session):
        response = client.post("/api/messages", json={
            "role": "user",
            "content": "Test entry"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["role"] == "user"
        assert data["content"] == "Test entry"
        assert data["reply_to_id"] is None
        assert "id" in data
        assert "created_at" in data

    def test_create_assistant_message_rejected(self, client):
        # Assistant messages are created server-side (retry/stream) only
        response = client.post("/api/messages", json={
            "role": "assistant",
            "content": "Forged reply",
        })
        assert response.status_code == 400

    def test_create_message_invalid_role(self, client):
        response = client.post("/api/messages", json={
            "role": "invalid",
            "content": "Test"
        })
        assert response.status_code == 400

    def test_create_message_empty_content(self, client):
        response = client.post("/api/messages", json={
            "role": "user",
            "content": "   "
        })
        assert response.status_code == 400

    def test_create_message_rejects_client_reply_to_id(self, client, sample_messages):
        # Clients must not attach a reply target to a new entry;
        # the model validator rejects reply_to_id from clients.
        response = client.post("/api/messages", json={
            "role": "user",
            "content": "A new entry",
            "reply_to_id": sample_messages[0].id,
        })
        assert response.status_code == 422
        assert "reply_to_id cannot be set by client" in response.text

    def test_list_messages(self, client, sample_messages):
        response = client.get("/api/messages")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 4
        # API returns newest first (descending created_at) for consistent pagination
        assert data[0]["content"] == "I'm also worried about my relationship."

    def test_list_messages_with_search(self, client, sample_messages):
        response = client.get("/api/messages?q=work")
        assert response.status_code == 200
        data = response.json()
        # Matches the user entry and the assistant reflection that mentions work
        assert len(data) == 2
        assert all("work" in m["content"].lower() for m in data)

    def test_list_messages_search_escapes_wildcards(self, client, db_session):
        # "100%" must match only the literal text, not act as a LIKE wildcard
        db_session.add_all([
            Message(role="user", content="I ran 100% today"),
            Message(role="user", content="I gave it 100 percent effort"),
        ])
        db_session.commit()

        response = client.get("/api/messages", params={"q": "100%"})
        assert response.status_code == 200
        contents = [m["content"] for m in response.json()]
        assert contents == ["I ran 100% today"]

    def test_list_messages_pagination(self, client, sample_messages):
        response = client.get("/api/messages?limit=2&offset=0")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

        response = client.get("/api/messages?limit=2&offset=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    def test_get_message(self, client, sample_messages):
        msg_id = sample_messages[0].id
        response = client.get(f"/api/messages/{msg_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == msg_id

    def test_get_message_not_found(self, client):
        response = client.get("/api/messages/99999")
        assert response.status_code == 404

    def test_update_message(self, client, sample_messages):
        msg_id = sample_messages[0].id
        response = client.patch(f"/api/messages/{msg_id}", json={
            "content": "Updated content"
        })
        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "Updated content"

    def test_update_message_not_found(self, client):
        response = client.patch("/api/messages/99999", json={"content": "Test"})
        assert response.status_code == 404

    def test_update_message_empty_content(self, client, sample_messages):
        msg_id = sample_messages[0].id
        response = client.patch(f"/api/messages/{msg_id}", json={"content": "   "})
        assert response.status_code == 400

    def test_delete_message(self, client, sample_messages):
        msg_id = sample_messages[0].id
        response = client.delete(f"/api/messages/{msg_id}")
        assert response.status_code == 204

        # Verify deleted
        response = client.get(f"/api/messages/{msg_id}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_message_cascades_replies(self, client, db_session):
        # Create user message with reply
        user_msg = Message(role="user", content="Parent")
        db_session.add(user_msg)
        await db_session.commit()
        await db_session.refresh(user_msg)

        reply_msg = Message(role="assistant", content="Reply", reply_to_id=user_msg.id)
        db_session.add(reply_msg)
        await db_session.commit()

        # Delete parent
        response = client.delete(f"/api/messages/{user_msg.id}")
        assert response.status_code == 204

        # Verify both deleted
        result = await db_session.execute(select(Message))
        remaining = result.scalars().all()
        assert len(remaining) == 0

    def test_delete_message_not_found(self, client):
        response = client.delete("/api/messages/99999")
        assert response.status_code == 404


class TestThemes:
    """Tests for theme detection endpoint."""

    def test_get_themes_empty(self, client):
        response = client.get("/api/themes")
        assert response.status_code == 200
        data = response.json()
        assert data == []

    def test_get_themes_with_messages(self, client, sample_messages):
        response = client.get("/api/themes")
        assert response.status_code == 200
        data = response.json()
        # Should detect "work" and "relationship" themes
        assert len(data) >= 1
        keywords = [t["keyword"] for t in data]
        assert "work" in keywords or "relationship" in keywords


class TestExport:
    """Tests for markdown export."""

    def test_export_empty(self, client):
        response = client.get("/api/export")
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/markdown; charset=utf-8"
        content = response.text
        assert "# InkWell Journal" in content
        assert "_No entries yet._" in content

    def test_export_with_messages(self, client, sample_messages):
        response = client.get("/api/export")
        assert response.status_code == 200
        content = response.text
        assert "# InkWell Journal" in content
        assert "Today" in content or "Yesterday" in content
        assert "overwhelmed at work" in content


class TestStreaming:
    """Tests for SSE streaming endpoint."""

    @pytest.mark.asyncio
    async def test_stream_reply(self, client, sample_messages, mock_ollama_client):
        from app.ai import get_ollama_client
        from app.main import app

        # Mock the streaming response
        async def mock_stream(*args, **kwargs):
            yield "This is a test "
            yield "reply from the "
            yield "AI companion."

        mock_ollama_client.stream_reply = mock_stream

        # Override dependency
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        try:
            # sample_messages[2] is a user message without a reply
            user_msg_id = sample_messages[2].id
            response = client.post(f"/api/messages/{user_msg_id}/stream")
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]
            assert "This is a test" in response.text
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_stream_reply_passes_newest_first_history(self, client, sample_messages, mock_ollama_client, mock_semantic_memory):
        # app.ai expects history newest-first and reverses it for the model;
        # the routes must not pre-reverse it.
        captured = {}

        async def mock_stream(history, themes, model=None):
            captured["history"] = list(history)
            yield "ok"

        mock_ollama_client.stream_reply = mock_stream

        from app.ai import get_ollama_client
        from app.main import app
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        try:
            response = client.post(f"/api/messages/{sample_messages[2].id}/stream")
            assert response.status_code == 200
        finally:
            app.dependency_overrides.clear()

        ids = [m.id for m in captured["history"]]
        assert ids == sorted(ids, reverse=True)

    @pytest.mark.asyncio
    async def test_stream_reply_ollama_failure_saves_nothing(self, client, sample_messages, mock_ollama_client, db_session, mock_semantic_memory):
        from app.ai import OllamaError, get_ollama_client
        from app.main import app

        async def failing_stream(*args, **kwargs):
            raise OllamaError("Could not reach Ollama. Is it running? Check the server logs for details.")
            yield

        mock_ollama_client.stream_reply = failing_stream
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        target = sample_messages[2]
        try:
            response = client.post(f"/api/messages/{target.id}/stream")
            assert "event: error" in response.text
        finally:
            app.dependency_overrides.clear()

        result = await db_session.execute(
            select(Message).where(Message.reply_to_id == target.id)
        )
        saved = result.scalars().all()
        assert saved == []

    @pytest.mark.asyncio
    async def test_stream_reply_empty_response_saves_nothing(self, client, sample_messages, mock_ollama_client, db_session, mock_semantic_memory):
        from app.ai import get_ollama_client
        from app.main import app

        async def empty_stream(*args, **kwargs):
            return
            yield

        mock_ollama_client.stream_reply = empty_stream
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        target = sample_messages[2]
        try:
            response = client.post(f"/api/messages/{target.id}/stream")
            assert "event: error" in response.text
        finally:
            app.dependency_overrides.clear()

        result = await db_session.execute(
            select(Message).where(Message.reply_to_id == target.id)
        )
        saved = result.scalars().all()
        assert saved == []

    def test_stream_reply_not_found(self, client):
        response = client.post("/api/messages/99999/stream")
        assert response.status_code == 404

    def test_stream_reply_not_user_message(self, client, sample_messages):
        # sample_messages[1] is an assistant message
        response = client.post(f"/api/messages/{sample_messages[1].id}/stream")
        assert response.status_code == 400

    def test_stream_reply_already_has_reply(self, client, sample_messages):
        # sample_messages[0] already has a reply (sample_messages[1])
        response = client.post(f"/api/messages/{sample_messages[0].id}/stream")
        assert response.status_code == 409


class TestRetry:
    """Tests for retry endpoint."""

    @pytest.mark.asyncio
    async def test_retry_message(self, client, sample_messages, mock_ollama_client, mock_semantic_memory):
        from app.ai import get_ollama_client
        from app.main import app

        async def mock_stream(*args, **kwargs):
            yield "Retry response."

        mock_ollama_client.stream_reply = mock_stream
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        try:
            # Find a user message without a reply
            user_without_reply = sample_messages[2]  # "Just the constant deadlines and meetings."
            response = client.post(f"/api/messages/{user_without_reply.id}/retry")
            assert response.status_code == 201
            data = response.json()
            assert data["role"] == "assistant"
            assert data["reply_to_id"] == user_without_reply.id
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_retry_ollama_failure_returns_502_and_saves_nothing(self, client, sample_messages, mock_ollama_client, db_session, mock_semantic_memory):
        from app.ai import OllamaError, get_ollama_client
        from app.main import app

        async def failing_stream(*args, **kwargs):
            raise OllamaError("Could not reach Ollama. Is it running? Check the server logs for details.")
            yield

        mock_ollama_client.stream_reply = failing_stream
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        target = sample_messages[2]
        try:
            response = client.post(f"/api/messages/{target.id}/retry")
            assert response.status_code == 502
            assert "Could not reach Ollama" in response.json()["detail"]
        finally:
            app.dependency_overrides.clear()

        result = await db_session.execute(
            select(Message).where(Message.reply_to_id == target.id)
        )
        saved = result.scalars().all()
        assert saved == []

    @pytest.mark.asyncio
    async def test_retry_passes_newest_first_history(self, client, sample_messages, mock_ollama_client, mock_semantic_memory):
        captured = {}

        async def mock_stream(history, themes, model=None):
            captured["history"] = list(history)
            yield "ok"

        mock_ollama_client.stream_reply = mock_stream

        from app.ai import get_ollama_client
        from app.main import app
        app.dependency_overrides[get_ollama_client] = lambda: mock_ollama_client

        try:
            response = client.post(f"/api/messages/{sample_messages[2].id}/retry")
            assert response.status_code == 201
        finally:
            app.dependency_overrides.clear()

        ids = [m.id for m in captured["history"]]
        assert ids == sorted(ids, reverse=True)

    def test_retry_already_has_reply(self, client, sample_messages):
        # sample_messages[0] already has a reply
        response = client.post(f"/api/messages/{sample_messages[0].id}/retry")
        assert response.status_code == 409

    def test_retry_not_user_message(self, client, sample_messages):
        response = client.post(f"/api/messages/{sample_messages[1].id}/retry")
        assert response.status_code == 400


class TestSecurityHeaders:
    """Tests for security headers."""

    def test_csp_header(self, client):
        response = client.get("/")
        assert response.status_code == 200
        csp = response.headers.get("content-security-policy")
        assert csp is not None
        assert "default-src 'self'" in csp
        assert "script-src 'self' 'nonce-" in csp
        assert "frame-ancestors 'none'" in csp

    def test_security_headers(self, client):
        response = client.get("/")
        assert response.headers.get("x-content-type-options") == "nosniff"
        assert response.headers.get("x-frame-options") == "DENY"
        assert response.headers.get("referrer-policy") == "same-origin"

    def test_csrf_protection_invalid_origin(self, client):
        response = client.post("/api/messages",
            json={"role": "user", "content": "Test"},
            headers={"Origin": "http://evil.com"}
        )
        assert response.status_code == 403

    def test_csrf_protection_valid_origin(self, client):
        response = client.post("/api/messages",
            json={"role": "user", "content": "Test"},
            headers={"Origin": "http://127.0.0.1:5173"}
        )
        assert response.status_code == 201

    def test_csrf_malformed_referer_fails_closed(self, client):
        # A malformed Referer must not crash the middleware (500) - fail closed instead
        response = client.post("/api/messages",
            json={"role": "user", "content": "Test"},
            headers={"Referer": "about:blank"}
        )
        assert response.status_code == 403

    def test_csp_blocks_plugin_objects(self, client):
        response = client.get("/")
        csp = response.headers.get("content-security-policy")
        assert "object-src 'none'" in csp


class TestFrontendRoutes:
    """Tests for frontend-serving routes."""

    def test_landing_page(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "InkWell" in response.text
        assert "First page" in response.text or "quiet place" in response.text

    def test_journal_page(self, client):
        response = client.get("/journal")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "InkWell" in response.text