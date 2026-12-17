"""Database initialization and session management (async)."""
from contextlib import asynccontextmanager
from typing import AsyncGenerator
from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)
from app.config import get_settings
from app.models import Message, Setting

settings = get_settings()

# Convert sqlite:/// to sqlite+aiosqlite:/// for async
def _make_async_url(url: str) -> str:
    if url.startswith("sqlite:///"):
        return url.replace("sqlite:///", "sqlite+aiosqlite:///")
    return url

async_database_url = _make_async_url(settings.database_url)

# Create async engine (for runtime)
async_engine: AsyncEngine = create_async_engine(
    async_database_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False},
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Also keep sync engine for migrations and tests
sync_engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False},
)

# Backward compatibility: export sync_engine as engine
engine = sync_engine

# Enable foreign key constraints for SQLite (sync engine for migrations)
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


async def init_db() -> None:
    """Initialize database - create tables if they don't exist (async)."""
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    await _run_migrations_async()


async def _run_migrations_async(target_engine=None) -> None:
    """Run schema migrations for existing databases (idempotent, async)."""
    from sqlalchemy import inspect

    engine = target_engine or async_engine

    async with engine.begin() as conn:
        # Check if message table exists
        def _inspect(sync_conn):
            inspector = inspect(sync_conn)
            return inspector.has_table("message")

        has_table = await conn.run_sync(_inspect)
        if not has_table:
            return

        # Get columns
        def _get_columns(sync_conn):
            inspector = inspect(sync_conn)
            return [c["name"] for c in inspector.get_columns("message")]

        columns = await conn.run_sync(_get_columns)

        # Migration: add reply_to_id column if missing
        if "reply_to_id" not in columns:
            await conn.execute(text("ALTER TABLE message ADD COLUMN reply_to_id INTEGER"))
            await conn.execute(text("CREATE INDEX IF NOT EXISTS ix_message_reply_to_id ON message (reply_to_id)"))
            print("Migration applied: added reply_to_id column")

        # Migration: one reply per user message
        def _get_indexes(sync_conn):
            inspector = inspect(sync_conn)
            return {i["name"] for i in inspector.get_indexes("message")}

        existing_indexes = await conn.run_sync(_get_indexes)
        if "ix_message_one_reply" not in existing_indexes:
            try:
                await conn.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_message_one_reply "
                    "ON message (reply_to_id) WHERE reply_to_id IS NOT NULL"
                ))
                print("Migration applied: unique index on reply_to_id")
            except Exception as e:
                # Pre-existing duplicate replies - deduplicate and retry
                print(f"Migration: duplicate replies found, deduplicating ({e})")
                await conn.execute(text(
                    "DELETE FROM message WHERE reply_to_id IS NOT NULL AND id NOT IN ("
                    "  SELECT MAX(id) FROM message WHERE reply_to_id IS NOT NULL GROUP BY reply_to_id"
                    ")"
                ))
                await conn.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_message_one_reply "
                    "ON message (reply_to_id) WHERE reply_to_id IS NOT NULL"
                ))
                print("Migration applied: unique index on reply_to_id after dedup")

        # Migration: normalize naive timestamps to timezone-aware UTC
        result = await conn.execute(text(
            "UPDATE message SET created_at = created_at || '+00:00' WHERE created_at NOT LIKE '%+%'"
        ))
        if result.rowcount:
            print(f"Migration applied: normalized {result.rowcount} naive timestamps to UTC")


def _run_migrations(target_engine=None) -> None:
    """Run schema migrations for existing databases (idempotent, sync).

    This is a synchronous wrapper for use in tests and lifespan init.
    """
    from sqlalchemy import inspect

    engine = target_engine or sync_engine

    with engine.begin() as conn:
        # Check if message table exists
        inspector = inspect(conn)
        if not inspector.has_table("message"):
            return

        # Get columns
        columns = [c["name"] for c in inspector.get_columns("message")]

        # Migration: add reply_to_id column if missing
        if "reply_to_id" not in columns:
            conn.execute(text("ALTER TABLE message ADD COLUMN reply_to_id INTEGER"))
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_message_reply_to_id ON message (reply_to_id)"))
            print("Migration applied: added reply_to_id column")

        # Migration: one reply per user message
        existing_indexes = {i["name"] for i in inspector.get_indexes("message")}
        if "ix_message_one_reply" not in existing_indexes:
            try:
                conn.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_message_one_reply "
                    "ON message (reply_to_id) WHERE reply_to_id IS NOT NULL"
                ))
                print("Migration applied: unique index on reply_to_id")
            except Exception as e:
                # Pre-existing duplicate replies - deduplicate and retry
                print(f"Migration: duplicate replies found, deduplicating ({e})")
                conn.execute(text(
                    "DELETE FROM message WHERE reply_to_id IS NOT NULL AND id NOT IN ("
                    "  SELECT MAX(id) FROM message WHERE reply_to_id IS NOT NULL GROUP BY reply_to_id"
                    ")"
                ))
                conn.execute(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_message_one_reply "
                    "ON message (reply_to_id) WHERE reply_to_id IS NOT NULL"
                ))
                print("Migration applied: unique index on reply_to_id after dedup")

        # Migration: normalize naive timestamps to timezone-aware UTC
        result = conn.execute(text(
            "UPDATE message SET created_at = created_at || '+00:00' WHERE created_at NOT LIKE '%+%'"
        ))
        if result.rowcount:
            print(f"Migration applied: normalized {result.rowcount} naive timestamps to UTC")


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session."""
    async with AsyncSessionLocal() as session:
        yield session


# Backward compatibility: sync session for lifespan and tests
def get_session():
    """Get synchronous database session (for lifespan init and tests)."""
    from sqlmodel import Session
    with Session(sync_engine) as session:
        yield session