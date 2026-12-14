"""Configuration management for InkWell backend."""
import os
from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "InkWell"
    debug: bool = False
    host: str = "127.0.0.1"
    port: int = 5001

    # Database - stored in LOCALAPPDATA outside synced folders
    database_url: str = Field(
        default_factory=lambda: _default_database_url(),
        description="SQLite database path",
    )

    # Ollama
    ollama_host: str = "http://127.0.0.1:11434"
    ollama_model: str = "gemma3:4b"
    ollama_timeout: float = 120.0

    # Security
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173", "http://127.0.0.1:3000", "http://localhost:3000"]
    )
    csp_nonce_length: int = 32

    # AI Behavior
    max_history_messages: int = 40
    max_history_chars: int = 12000
    theme_threshold: int = 2


def _default_database_url() -> str:
    """Get default database path in LOCALAPPDATA/InkWell."""
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path.home() / ".local" / "share"
    db_dir = base / "InkWell"
    db_dir.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{db_dir / 'inkwell.db'}"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
