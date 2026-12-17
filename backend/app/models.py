"""SQLModel database models for InkWell."""
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import backref
from sqlmodel import Field, SQLModel, Relationship
from pydantic import field_serializer, field_validator


class Message(SQLModel, table=True):
    """Journal message - user entry or AI reply."""

    __tablename__ = "message"

    id: Optional[int] = Field(default=None, primary_key=True)
    role: str = Field(index=True)  # "user" or "assistant"
    content: str
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), index=True
    )
    reply_to_id: Optional[int] = Field(
        default=None, foreign_key="message.id", index=True, unique=True
    )

    # Self-referential relationship for replies
    reply_to: Optional["Message"] = Relationship(
        sa_relationship_kwargs={
            "remote_side": "Message.id",
            "backref": backref("replies", cascade="all, delete-orphan"),
        }
    )

    @field_serializer("created_at")
    def serialize_dt(self, dt: datetime) -> str:
        return dt.isoformat()

    def is_user(self) -> bool:
        return self.role == "user"

    def is_assistant(self) -> bool:
        return self.role == "assistant"


class MessageCreate(SQLModel):
    """Schema for creating a new message. Replies are always created server-side."""
    role: str
    content: str
    reply_to_id: Optional[int] = None

    @field_validator("content")
    @classmethod
    def validate_content_length(cls, v: str) -> str:
        if len(v) > 20000:  # 20 KB max
            raise ValueError("Content too long (max 20000 characters)")
        return v

    @field_validator("reply_to_id", mode="before")
    @classmethod
    def reject_reply_to_id(cls, v):
        # Clients must not supply reply_to_id; it's set server-side only
        if v is not None:
            raise ValueError("reply_to_id cannot be set by client")
        return v


class MessageRead(SQLModel):
    """Schema for reading a message (API response)."""
    id: int
    role: str
    content: str
    created_at: str
    reply_to_id: Optional[int] = None

    @field_validator("created_at", mode="before")
    @classmethod
    def convert_created_at(cls, v: datetime | str) -> str:
        if isinstance(v, datetime):
            return v.isoformat()
        return v


class MessageUpdate(SQLModel):
    """Schema for updating a message."""
    content: str


class Theme(SQLModel):
    """Detected recurring theme (computed, not stored)."""
    keyword: str
    count: int
    label: str


THEME_KEYWORDS = {
    "work": ["work", "job", "career", "boss", "colleague", "meeting", "deadline", "project", "office", "salary"],
    "school": ["school", "university", "college", "class", "exam", "study", "homework", "professor", "grade", "assignment"],
    "relationship": ["relationship", "partner", "boyfriend", "girlfriend", "spouse", "husband", "wife", "dating", "breakup", "friend"],
    "stress": ["stress", "anxiety", "overwhelmed", "pressure", "burnout", "tense", "worried", "panic", "nervous"],
    "self": ["self", "identity", "purpose", "meaning", "values", "beliefs", "growth", "change", "decision", "confused"],
    "sleep": ["sleep", "insomnia", "tired", "exhausted", "fatigue", "nap", "wake", "bed", "rest", "nightmare"],
    "health": ["health", "doctor", "hospital", "medicine", "symptom", "pain", "illness", "therapy", "treatment", "diagnosis"],
    "money": ["money", "finance", "debt", "budget", "expensive", "afford", "bill", "rent", "mortgage", "savings"],
}

THEME_LABELS = {
    "work": "Work",
    "school": "School",
    "relationship": "Relationships",
    "stress": "Stress & Anxiety",
    "self": "Self & Identity",
    "sleep": "Sleep",
    "health": "Health",
    "money": "Money",
}


class Setting(SQLModel, table=True):
    """User preference settings (key-value store)."""

    __tablename__ = "setting"

    key: str = Field(primary_key=True)
    value: str
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class Feedback(SQLModel, table=True):
    """User feedback on AI reflections (👍/👎)."""

    __tablename__ = "feedback"

    id: Optional[int] = Field(default=None, primary_key=True)
    message_id: int = Field(foreign_key="message.id", index=True)
    helpful: bool  # True = 👍, False = 👎
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), index=True
    )


class FeedbackCreate(SQLModel):
    """Schema for submitting feedback on a reflection."""
    message_id: int
    helpful: bool
