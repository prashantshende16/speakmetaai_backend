from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class LearningDay(Base, TimestampMixin):
    __tablename__ = "learning_days"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    day_number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    objectives_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    is_unlocked_by_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    lessons: Mapped[List["Lesson"]] = relationship(
        back_populates="learning_day", cascade="all, delete-orphan"
    )


class Lesson(Base, TimestampMixin):
    __tablename__ = "lessons"
    __table_args__ = (Index("ix_lessons_day_id", "learning_day_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learning_day_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("learning_days.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    difficulty_level: Mapped[str] = mapped_column(String(30), nullable=False, default="Beginner")
    content_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    examples_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    mini_test_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    learning_day: Mapped["LearningDay"] = relationship(back_populates="lessons")


class LessonProgress(Base, TimestampMixin):
    __tablename__ = "lesson_progress"
    __table_args__ = (
        Index("ix_lesson_progress_user_lesson", "user_id", "lesson_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    lesson_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False
    )
    is_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Vocabulary(Base, TimestampMixin):
    __tablename__ = "vocabulary"
    __table_args__ = (Index("ix_vocabulary_word", "word"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    word: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    part_of_speech: Mapped[str] = mapped_column(String(40), nullable=False, default="noun")
    english_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    marathi_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    hindi_meaning: Mapped[str] = mapped_column(Text, nullable=False)
    example_sentence: Mapped[str] = mapped_column(Text, nullable=False)
    pronunciation_guide: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    difficulty_level: Mapped[str] = mapped_column(String(30), nullable=False, default="Beginner")
    day_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)


class UserVocabulary(Base, TimestampMixin):
    __tablename__ = "user_vocabulary"
    __table_args__ = (Index("ix_user_vocabulary_user_word", "user_id", "vocabulary_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    vocabulary_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vocabulary.id", ondelete="CASCADE"), nullable=False
    )
    is_favourite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_learned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    practice_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class FavouriteSentence(Base, TimestampMixin):
    __tablename__ = "favourite_sentences"
    __table_args__ = (Index("ix_favourite_sentences_user_id", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    english_sentence: Mapped[str] = mapped_column(Text, nullable=False)
    native_sentence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    native_language: Mapped[str] = mapped_column(String(30), nullable=False, default="Marathi")
    source_module: Mapped[str] = mapped_column(String(50), nullable=False, default="translation")
