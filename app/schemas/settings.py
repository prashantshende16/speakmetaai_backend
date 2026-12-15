from typing import Optional
from pydantic import BaseModel, Field


class SettingsResponse(BaseModel):
    native_language: str
    english_level: str
    learning_goal: str
    daily_practice_minutes: int
    preferred_ai_voice: str
    preferred_explanation_language: str
    speech_rate: str
    auto_speak_ai: bool
    default_conversation_mode: str
    theme_mode: str = "system"


class SettingsUpdate(BaseModel):
    native_language: Optional[str] = Field(default=None, pattern="^(Marathi|Hindi)$")
    english_level: Optional[str] = Field(default=None, pattern="^(Beginner|Intermediate|Advanced)$")
    learning_goal: Optional[str] = Field(default=None, max_length=60)
    daily_practice_minutes: Optional[int] = Field(default=None, ge=5, le=180)
    preferred_ai_voice: Optional[str] = Field(default=None, max_length=60)
    preferred_explanation_language: Optional[str] = Field(
        default=None, pattern="^(Marathi|Hindi|English)$"
    )
    speech_rate: Optional[str] = Field(default=None, pattern="^(slow|normal|fast)$")
    auto_speak_ai: Optional[bool] = None
    default_conversation_mode: Optional[str] = Field(default=None, pattern="^(voice|learning)$")
    theme_mode: Optional[str] = Field(default=None, pattern="^(light|dark|system)$")
