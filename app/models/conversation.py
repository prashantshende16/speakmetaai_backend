from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class ConversationSession(Base, TimestampMixin):
    __tablename__ = "conversation_sessions"
    __table_args__ = (Index("ix_conversation_sessions_user_id", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    topic: Mapped[str] = mapped_column(String(150), nullable=False, default="Free Conversation")
    scenario_type: Mapped[str] = mapped_column(String(80), nullable=False, default="free")
    mode: Mapped[str] = mapped_column(String(30), nullable=False, default="voice")
    difficulty_level: Mapped[str] = mapped_column(String(30), nullable=False, default="Beginner")
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_words_spoken: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    messages: Mapped[List["ConversationMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ConversationMessage(Base, TimestampMixin):
    __tablename__ = "conversation_messages"
    __table_args__ = (Index("ix_conversation_messages_session_id", "session_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("conversation_sessions.id", ondelete="CASCADE"), nullable=False
    )
    sender: Mapped[str] = mapped_column(String(20), nullable=False)  # "user" or "ai"
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    native_translation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    grammar_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    session: Mapped["ConversationSession"] = relationship(back_populates="messages")


class SentenceCorrection(Base, TimestampMixin):
    __tablename__ = "sentence_corrections"
    __table_args__ = (
        Index("ix_sentence_corrections_user_id", "user_id"),
        Index("ix_sentence_corrections_mistake_type", "mistake_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    original_sentence: Mapped[str] = mapped_column(Text, nullable=False)
    corrected_sentence: Mapped[str] = mapped_column(Text, nullable=False)
    native_translation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    grammar_explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    mistake_type: Mapped[str] = mapped_column(String(60), nullable=False, default="None")
    natural_alternative: Mapped[str] = mapped_column(Text, nullable=False, default="")
    difficulty_level: Mapped[str] = mapped_column(String(30), nullable=False, default="Beginner")
    example_sentences_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    pronunciation_tip: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_correct_already: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
