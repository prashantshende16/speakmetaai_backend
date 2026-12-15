from datetime import datetime
from typing import List
from pydantic import BaseModel, Field


class CorrectionCheckRequest(BaseModel):
    sentence: str = Field(..., min_length=1, max_length=1000)
    input_language: str = Field(default="English", pattern="^(English|Marathi|Hindi)$")


class CorrectionResponse(BaseModel):
    id: int
    original_sentence: str
    corrected_sentence: str
    native_translation: str
    grammar_explanation: str
    mistake_type: str
    natural_alternative: str
    difficulty_level: str
    example_sentences: List[str]
    pronunciation_tip: str
    is_correct_already: bool
    created_at: datetime


class CommonMistakeSummary(BaseModel):
    mistake_type: str
    count: int
    latest_example: str
    latest_correction: str
