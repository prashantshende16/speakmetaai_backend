from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ConversationStartRequest(BaseModel):
    topic: str = Field(default="Daily Life & Introductions", max_length=150)
    scenario_type: str = Field(default="free", max_length=80)
    mode: str = Field(default="voice", pattern="^(voice|learning)$")


class ConversationMessageRequest(BaseModel):
    session_id: int
    user_message: str = Field(..., min_length=1, max_length=1500)
    mode: Optional[str] = Field(default=None, pattern="^(voice|learning)$")


class ConversationEndRequest(BaseModel):
    session_id: int
    duration_seconds: int = Field(default=60, ge=0, le=7200)


class ConversationTurnResponse(BaseModel):
    session_id: int
    ai_response: str
    corrected_sentence: Optional[str] = None
    native_translation: Optional[str] = None
    grammar_explanation: Optional[str] = None
    detected_mistake_type: str = "None"
    suggested_replies: List[str] = []
    total_words_spoken: int = 0


class ConversationMessageOut(BaseModel):
    id: int
    sender: str
    message_text: str
    corrected_text: Optional[str] = None
    native_translation: Optional[str] = None
    grammar_explanation: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationSessionOut(BaseModel):
    id: int
    topic: str
    scenario_type: str
    mode: str
    difficulty_level: str
    duration_seconds: int
    total_words_spoken: int
    created_at: datetime
    ended_at: Optional[datetime] = None
    messages: List[ConversationMessageOut] = []

    model_config = {"from_attributes": True}
