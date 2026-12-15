from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LearningPreferenceOut(BaseModel):
    preferred_ai_voice: str
    preferred_explanation_language: str
    speech_rate: str
    auto_speak_ai: bool
    default_conversation_mode: str

    model_config = {"from_attributes": True}


class ProfileCreateUpdate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    native_language: str = Field(default="Marathi", pattern="^(Marathi|Hindi)$")
    english_level: str = Field(default="Beginner", pattern="^(Beginner|Intermediate|Advanced)$")
    learning_goal: str = Field(default="Daily Communication", max_length=60)
    daily_practice_minutes: int = Field(default=20, ge=5, le=180)
    preferred_ai_voice: str = Field(default="en-IN-default", max_length=60)
    preferred_explanation_language: str = Field(default="Marathi", pattern="^(Marathi|Hindi|English)$")
    speech_rate: str = Field(default="normal", pattern="^(slow|normal|fast)$")
    auto_speak_ai: bool = True
    default_conversation_mode: str = Field(default="voice", pattern="^(voice|learning)$")


class ProfileResponse(BaseModel):
    id: int
    name: str
    native_language: str
    english_level: str
    learning_goal: str
    daily_practice_minutes: int
    onboarding_completed: bool
    preferences: Optional[LearningPreferenceOut] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
