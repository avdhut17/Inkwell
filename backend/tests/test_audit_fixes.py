"""Tests for the audit fixes: one reply per entry, theme word boundaries,
export day labels, and lifespan table creation."""
import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy import create_engine, inspect, text
from sqlmodel import SQLModel, Session

from app.models import Message, Setting
from app.memory import detect_themes
from app.export import export_to_markdown, format_date_group
from app.database import _run_migrations


class TestOneReplyPerEntry:
    """A user message must never accumulate two replies."""

    def test_duplicate_reply_is_rejected_by_the_index(self):
        engine = create_engine("sqlite:///:memory:")
        SQLModel.metadata.create_all(engine)

        with Session(engine) as session:
            user_msg = Message(role="user", content="Hello")
            session.add(user_msg)
            session.commit()
            session.refresh(user_msg)

            session.add(Message(role="assistant", content="First", reply_to_id=user_msg.id))
            session.commit()

            # The second reply is what the streaming race would produce
            session.add(Message(role="assistant", content="Second", reply_to_id=user_msg.id))
            with pytest.raises(Exception) as exc:
                session.commit()
            assert "unique" in str(exc.value).lower() or "IntegrityError" in type(exc.value).__name__

    def test_user_messages_may_all_have_null_reply(self):
        """reply_to_id is NULL for entries; NULLs must not collide."""
        engine = create_engine("sqlite:///:memory:")
        SQLModel.metadata.create_all(engine)

        with Session(engine) as session:
            for i in range(5):
                session.add(Message(role="user", content=f"Entry {i}"))
            session.commit()

            rows = session.exec(text("SELECT COUNT(*) FROM message")).all()
        assert rows[0][0] == 5

    def test_migration_creates_unique_index_and_dedupes(self):
        """Old databases may hold duplicates from the check-then-write race."""
        engine = create_engine("sqlite:///:memory:")

        with engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE message (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role VARCHAR NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME NOT NULL,
                    reply_to_id INTEGER
                )
            """))
            conn.execute(text(
                "INSERT INTO message (role, content, created_at, reply_to_id) VALUES "
                "('user', 'parent', '2024-01-01T00:00:00+00:00', NULL),"
                "('assistant', 'first', '2024-01-01T00:01:00+00:00', 1),"
                "('assistant', 'second', '2024-01-01T00:02:00+00:00', 1)"
            ))
            conn.commit()

        _run_migrations(engine)

        indexes = {i["name"] for i in inspect(engine).get_indexes("message")}
        assert "ix_message_one_reply" in indexes

        with Session(engine) as session:
            replies = session.exec(
                text("SELECT content FROM message WHERE reply_to_id = 1")
            ).all()
        # Only the newest duplicate survives
        assert [r[0] for r in replies] == ["second"]

    def test_migration_is_idempotent(self):
        engine = create_engine("sqlite:///:memory:")
        SQLModel.metadata.create_all(engine)
        _run_migrations(engine)
        _run_migrations(engine)


class TestThemeWordBoundaries:
    """'work' must not match 'workshop' or 'homework'."""

    def test_substring_no_longer_counts(self):
        # "deadline" is itself a work keyword, so keep it out of this case
        msg = Message(role="user", content="I had a workshop and a long homework list.")
        with patch("app.memory.get_settings") as mock_settings:
            mock_settings.return_value.theme_threshold = 1
            themes = detect_themes([msg])
        work = [t for t in themes if t["keyword"] == "work"]
        assert work == [], "'work' matched inside 'workshop'/'homework'"

    def test_real_word_still_counts(self):
        msg = Message(role="user", content="Work was heavy today, lots of work.")
        with patch("app.memory.get_settings") as mock_settings:
            mock_settings.return_value.theme_threshold = 2
            themes = detect_themes([msg])
        assert themes[0]["keyword"] == "work"
        assert themes[0]["count"] == 2

    def test_threshold_respected(self):
        msg = Message(role="user", content="work one")
        with patch("app.memory.get_settings") as mock_settings:
            mock_settings.return_value.theme_threshold = 2
            themes = detect_themes([msg])
        assert themes == []

    def test_plurals_still_count(self):
        """Regression check: \bmeeting\b must not lose "meetings"."""
        msg = Message(role="user", content="Too many meetings and deadlines.")
        with patch("app.memory.get_settings") as mock_settings:
            mock_settings.return_value.theme_threshold = 2
            themes = detect_themes([msg])
        work = [t for t in themes if t["keyword"] == "work"]
        assert work, "word-boundary matching broke plural keywords"
        assert work[0]["count"] == 2


class TestExportDayLabels:
    """Dates are stored UTC; the label must be local."""

    def test_recent_entry_is_today(self):
        now_local = datetime.now().astimezone()
        assert format_date_group(now_local.astimezone(timezone.utc)) == "Today"

    def test_old_entry_shows_a_date(self):
        old = datetime.now(timezone.utc) - timedelta(days=10)
        label = format_date_group(old)
        assert label != "Today"
        assert label != "Yesterday"
        assert str(old.astimezone().year) in label

    def test_grouping_by_date(self):
        now = datetime.now()
        with Session(create_engine("sqlite:///:memory:")) as session:
            pass
        engine = create_engine("sqlite:///:memory:")
        SQLModel.metadata.create_all(engine)
        with Session(engine) as session:
            session.add(Message(role="user", content="Hello"))
            session.add(Message(role="assistant", content="Hi there", reply_to_id=1))
            session.commit()
            msgs = session.exec(text("SELECT role, content, created_at, reply_to_id, id FROM message")).all()

        class FakeMsg:
            def __init__(self, row):
                self.role, self.content, self.created_at, self.reply_to_id, self.id = row
                self.created_at = datetime.fromisoformat(self.created_at)

        md = export_to_markdown([FakeMsg(m) for m in msgs])
        assert "# InkWell Journal" in md
        assert "Hello" in md
        assert "Hi there" in md


class TestLifespanCreatesTables:
    """A fresh install has no database file yet; lifespan must create one."""

    def test_lifespan_runs_init_db(self):
        from app import main as app_main

        with patch.object(app_main, "init_db") as mock_init:
            import asyncio

            async def run():
                async with app_main.lifespan(app_main.app):
                    pass

            asyncio.run(run())

        mock_init.assert_called_once()


class TestPullModel:
    """pull_model must actually iterate the stream (see the RuntimeWarning
    about AsyncClient.pull never being awaited)."""

    @staticmethod
    def _fake_pull(*, stream=False):
        """Mimic ollama 0.6.5: AsyncClient.pull is a plain `async def` that
        RETURNS an async generator. Calling it yields a coroutine."""

        async def pull(model, *, insecure=False, stream=stream):
            assert stream is True

            async def gen():
                for status in ["pulling manifest", "pulling 3b", "success"]:
                    yield {"status": status}

            return gen()

        return pull

    @pytest.mark.asyncio
    async def test_pull_yields_progress(self):
        from app.ai import OllamaClient

        mock_client = MagicMock()
        mock_client.pull = self._fake_pull()

        with patch("app.ai.ollama.AsyncClient", return_value=mock_client):
            client = OllamaClient()
            statuses = [s async for s in client.pull_model("gemma3:1b")]

        assert statuses == ["pulling manifest", "pulling 3b", "success"]

    @pytest.mark.asyncio
    async def test_pull_awaits_the_coroutine(self):
        """Regression: an un-awaited pull raises TypeError here."""
        from app.ai import OllamaClient

        mock_client = MagicMock()
        mock_client.pull = self._fake_pull()

        with patch("app.ai.ollama.AsyncClient", return_value=mock_client):
            client = OllamaClient()
            statuses = [s async for s in client.pull_model("gemma3:1b")]

        # The coroutine from pull() must be awaited before iterating; if the
        # fix is reverted this raises "coroutine object is not an async
        # iterator" instead of returning the statuses.
        assert statuses == ["pulling manifest", "pulling 3b", "success"]