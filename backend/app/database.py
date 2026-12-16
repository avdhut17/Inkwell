"""Database initialization and session management."""
from sqlmodel import SQLModel, Session, create_engine
from sqlalchemy import event
from sqlalchemy.engine import Engine
from app.config import get_settings
from app.models import Message, Setting


settings = get_settings()

# Create engine with SQLite
engine = create_engine(
    settings.database_url,
    echo=settings.debug,
    connect_args={"check_same_thread": False},  # Needed for SQLite with FastAPI
)

# Enable foreign key constraints for SQLite
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def init_db() -> None:
    """Initialize database - create tables if they don't exist."""
    SQLModel.metadata.create_all(engine)
    _run_migrations()


def _run_migrations(target_engine=None) -> None:
    """Run schema migrations for existing databases (idempotent)."""
    from sqlalchemy import inspect, text

    if target_engine is None:
        target_engine = engine

    inspector = inspect(target_engine)
    if not inspector.has_table("message"):
        return

    columns = [c["name"] for c in inspector.get_columns("message")]

    with Session(target_engine) as session:
        # Migration: add reply_to_id column if missing
        if "reply_to_id" not in columns:
            session.exec(text("ALTER TABLE message ADD COLUMN reply_to_id INTEGER"))
            session.exec(text("CREATE INDEX IF NOT EXISTS ix_message_reply_to_id ON message (reply_to_id)"))
            session.commit()
            print("Migration applied: added reply_to_id column")

        # Migration: one reply per user message.
        # Partial index: user entries have reply_to_id NULL, and SQLite
        # treats NULLs as distinct, but the WHERE clause keeps the intent clear
        # and avoids a full-table rebuild.
        existing_indexes = {i["name"] for i in inspector.get_indexes("message")}
        if "ix_message_one_reply" not in existing_indexes:
            try:
                session.exec(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_message_one_reply "
                    "ON message (reply_to_id) WHERE reply_to_id IS NOT NULL"
                ))
                session.commit()
                print("Migration applied: unique index on reply_to_id")
            except Exception as e:
                # Pre-existing duplicate replies (from the old check-then-write
                # race) would make the index fail to build. Keep the newest of
                # each group and retry rather than blocking startup.
                session.rollback()
                print(f"Migration: duplicate replies found, deduplicating ({e})")
                session.exec(text(
                    "DELETE FROM message WHERE reply_to_id IS NOT NULL AND id NOT IN ("
                    "  SELECT MAX(id) FROM message WHERE reply_to_id IS NOT NULL GROUP BY reply_to_id"
                    ")"
                ))
                session.commit()
                session.exec(text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS ix_message_one_reply "
                    "ON message (reply_to_id) WHERE reply_to_id IS NOT NULL"
                ))
                session.commit()
                print("Migration applied: unique index on reply_to_id after dedup")

        # Migration: normalize naive timestamps to timezone-aware UTC
        # (SQLModel >= 0.0.24 requires tz-aware datetimes; '+' never appears
        # in the naive ISO format, so this is idempotent)
        result = session.exec(
            text("UPDATE message SET created_at = created_at || '+00:00' WHERE created_at NOT LIKE '%+%'")
        )
        if result.rowcount:
            session.commit()
            print(f"Migration applied: normalized {result.rowcount} naive timestamps to UTC")


def get_session() -> Session:
    """Get database session."""
    with Session(engine) as session:
        yield session
