from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profiles"
    __table_args__ = (
        Index("ix_user_profiles_email", "email"),
        Index("ix_user_profiles_auth_token", "auth_token"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(180), unique=True, nullable=True)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    auth_token: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True)
    native_language: Mapped[str] = mapped_column(String(30), nullable=False, default="Marathi")
    english_level: Mapped[str] = mapped_column(String(30), nullable=False, default="Beginner")
    learning_goal: Mapped[str] = mapped_column(String(60), nullable=False, default="Daily Communication")
    daily_practice_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    preferences: Mapped[Optional["LearningPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class LearningPreference(Base, TimestampMixin):
    __tablename__ = "learning_preferences"
    __table_args__ = (Index("ix_learning_preferences_user_id", "user_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    preferred_ai_voice: Mapped[str] = mapped_column(String(60), nullable=False, default="en-IN-default")
    preferred_explanation_language: Mapped[str] = mapped_column(
        String(30), nullable=False, default="Marathi"
    )
    speech_rate: Mapped[str] = mapped_column(String(20), nullable=False, default="normal")
    auto_speak_ai: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    default_conversation_mode: Mapped[str] = mapped_column(
        String(30), nullable=False, default="voice"
    )

    user: Mapped["UserProfile"] = relationship(back_populates="preferences")


class AppSetting(Base, TimestampMixin):
    __tablename__ = "app_settings"
    __table_args__ = (Index("ix_app_settings_key", "setting_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("user_profiles.id", ondelete="CASCADE"), nullable=True
    )
    setting_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    setting_value: Mapped[str] = mapped_column(Text, nullable=False, default="")
