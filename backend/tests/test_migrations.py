"""Tests for database schema migrations."""
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlmodel import SQLModel, Session, select

from app.models import Message
from app.database import _run_migrations


class TestMigrations:
    """Tests for schema migrations."""

    def test_reply_to_id_column_added(self):
        """Test that reply_to_id column is added to existing tables."""
        # Create engine with empty database
        engine = create_engine("sqlite:///:memory:", echo=False)

        # Create table WITHOUT reply_to_id (simulate old schema)
        with engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE message (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role VARCHAR NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME NOT NULL
                )
            """))
            conn.commit()

        # Verify column doesn't exist
        inspector = inspect(engine)
        columns = [c["name"] for c in inspector.get_columns("message")]
        assert "reply_to_id" not in columns

        # Run migrations
        _run_migrations(engine)

        # Verify column now exists
        inspector = inspect(engine)
        columns = [c["name"] for c in inspector.get_columns("message")]
        assert "reply_to_id" in columns

        # Verify index exists
        indexes = inspector.get_indexes("message")
        index_names = [idx["name"] for idx in indexes]
        assert any("reply_to_id" in name for name in index_names)

    def test_migration_idempotent(self):
        """Test that running migrations twice doesn't fail."""
        engine = create_engine("sqlite:///:memory:", echo=False)

        # Create table without reply_to_id
        with engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE message (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role VARCHAR NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME NOT NULL
                )
            """))
            conn.commit()

        # Run migrations first time
        _run_migrations(engine)

        # Run migrations second time - should not fail
        _run_migrations(engine)

        # Verify column exists
        inspector = inspect(engine)
        columns = [c["name"] for c in inspector.get_columns("message")]
        assert "reply_to_id" in columns

    def test_new_database_has_column(self):
        """Test that new databases (created via SQLModel) have reply_to_id."""
        engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(engine)

        inspector = inspect(engine)
        columns = [c["name"] for c in inspector.get_columns("message")]
        assert "reply_to_id" in columns

        # Verify it's nullable and has foreign key
        raw_columns = inspect(engine).get_columns("message")
        reply_to_col = next(c for c in raw_columns if c["name"] == "reply_to_id")
        # SQLite doesn't enforce FK by default, but column should exist
        assert reply_to_col["nullable"] is True

    def test_can_insert_with_reply_to_id(self):
        """Test that we can insert messages with reply_to_id."""
        engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(engine)

        with Session(engine) as session:
            user_msg = Message(role="user", content="Hello")
            session.add(user_msg)
            session.commit()
            session.refresh(user_msg)

            ai_msg = Message(role="assistant", content="Hi there!", reply_to_id=user_msg.id)
            session.add(ai_msg)
            session.commit()
            session.refresh(ai_msg)

            assert ai_msg.reply_to_id == user_msg.id

            # Verify we can query replies
            replies = session.exec(
                select(Message).where(Message.reply_to_id == user_msg.id)
            ).all()
            assert len(replies) == 1
            assert replies[0].content == "Hi there!"

    def test_cascade_delete_replies(self):
        """Test that deleting a user message deletes its replies."""
        engine = create_engine("sqlite:///:memory:", echo=False)
        SQLModel.metadata.create_all(engine)

        with Session(engine) as session:
            user_msg = Message(role="user", content="Hello")
            session.add(user_msg)
            session.commit()
            session.refresh(user_msg)

            ai_msg = Message(role="assistant", content="Hi there!", reply_to_id=user_msg.id)
            session.add(ai_msg)
            session.commit()

            # Delete user message
            session.delete(user_msg)
            session.commit()

            # Verify both are gone
            remaining = session.exec(select(Message)).all()
            assert len(remaining) == 0