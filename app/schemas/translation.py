from datetime import datetime
from typing import List
from pydantic import BaseModel, Field


class WordMeaningItem(BaseModel):
    source: str
    english: str


class SimilarSentenceItem(BaseModel):
    english: str
    native: str


class TranslationRequest(BaseModel):
    sentence: str = Field(..., min_length=1, max_length=1000)
    source_language: str = Field(default="Marathi", pattern="^(Marathi|Hindi)$")


class TranslationResponse(BaseModel):
    source_sentence: str
    source_language: str
    natural_english: str
    word_by_word: List[WordMeaningItem]
    sentence_structure_tip: str
    similar_sentences: List[SimilarSentenceItem]
    pronunciation_tip: str


class FavouriteSentenceRequest(BaseModel):
    english_sentence: str = Field(..., min_length=1, max_length=1000)
    native_sentence: str = Field(default="", max_length=1000)
    native_language: str = Field(default="Marathi", pattern="^(Marathi|Hindi)$")
    source_module: str = Field(default="translation", max_length=50)


class FavouriteSentenceOut(BaseModel):
    id: int
    english_sentence: str
    native_sentence: str
    native_language: str
    source_module: str
    created_at: datetime

    model_config = {"from_attributes": True}
