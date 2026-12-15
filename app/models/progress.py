from datetime import date
from typing import Optional

from sqlalchemy import Date, Float, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TimestampMixin


class DailyProgress(Base, TimestampMixin):
    __tablename__ = "daily_progress"
    __table_args__ = (Index("ix_daily_progress_user_date", "user_id", "practice_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=False
    )
    practice_date: Mapped[date] = mapped_column(Date, nullable=False)
    speaking_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sessions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    words_spoken: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    words_learned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sentences_corrected: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    grammar_accuracy: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class LearningStreak(Base, TimestampMixin):
    __tablename__ = "learning_streaks"
    __table_args__ = (Index("ix_learning_streaks_user_id", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    current_streak_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    longest_streak_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_practice_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
