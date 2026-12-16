"""Configuration management for InkWell backend."""
import os
import warnings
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
    port: int = 5000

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
    s = Settings()
    # Warn if HOST is set to 0.0.0.0 - this exposes the unauthenticated API to LAN
    if s.host == "0.0.0.0":
        warnings.warn(
            "SECURITY WARNING: HOST=0.0.0.0 exposes the unauthenticated InkWell API "
            "to the local network. Anyone on the LAN can read/write journal entries "
            "and trigger AI generations. Use only in trusted networks.",
            RuntimeWarning,
            stacklevel=2,
        )
    return s
