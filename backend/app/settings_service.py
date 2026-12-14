"""Settings service - handles user preferences persistence."""
from datetime import datetime, timezone

from sqlmodel import Session

from app.config import get_settings
from app.database import engine
from app.models import Setting


def get_effective_model() -> str:
    """Get the active model from database, falling back to env var."""
    try:
        with Session(engine) as session:
            setting = session.get(Setting, "ollama_model")
            if setting and setting.value:
                return setting.value
    except Exception:
        pass
    # Fallback to environment/settings default
    return get_settings().ollama_model


def set_effective_model(model: str) -> None:
    """Persist the active model to database."""
    with Session(engine) as session:
        setting = session.get(Setting, "ollama_model")
        if setting:
            setting.value = model
            setting.updated_at = datetime.now(timezone.utc)
        else:
            setting = Setting(key="ollama_model", value=model)
        session.add(setting)
        session.commit()