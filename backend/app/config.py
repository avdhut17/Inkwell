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
    # Explicit opt-in required to bind to 0.0.0.0 (LAN exposure).
    # Must set INKWELL_ALLOW_LAN=1 in environment to allow it.
    allow_lan: bool = Field(
        default=False,
        description="Allow binding to 0.0.0.0 (LAN exposure). Requires explicit opt-in.",
    )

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

    # Validate LAN binding opt-in
    if s.host == "0.0.0.0" and not s.allow_lan:
        raise RuntimeError(
            "SECURITY ERROR: Binding to 0.0.0.0 (LAN) is not allowed without explicit opt-in.\n"
            "InkWell is a local-first, single-user journal with no authentication.\n"
            "Exposing it to the network would allow anyone on the LAN to read/write\n"
            "journal entries and trigger AI generations.\n\n"
            "To allow LAN binding (NOT RECOMMENDED), set environment variable:\n"
            "  ALLOW_LAN=1\n\n"
            "Otherwise, keep the default HOST=127.0.0.1 for local-only access."
        )

    # Warn if LAN opt-in is explicitly set (still dangerous)
    if s.host == "0.0.0.0" and s.allow_lan:
        warnings.warn(
            "SECURITY WARNING: HOST=0.0.0.0 with INKWELL_ALLOW_LAN=1 exposes the "
            "unauthenticated InkWell API to the local network. Anyone on the LAN "
            "can read/write journal entries and trigger AI generations. "
            "Use only in trusted networks.",
            RuntimeWarning,
            stacklevel=2,
        )
    return s
