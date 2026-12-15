from sqlalchemy.orm import Session

from app.core.gemini_client import gemini_client
from app.models.user import UserProfile
from app.prompts.english_teacher import build_translation_prompt
from app.schemas.translation import (
    SimilarSentenceItem,
    TranslationResponse,
    WordMeaningItem,
)
from app.services.progress_tracker import record_daily_activity


async def translate_to_natural_english(
    db: Session,
    user: UserProfile,
    sentence: str,
    source_language: str,
) -> TranslationResponse:
    explanation_lang = (
        user.preferences.preferred_explanation_language
        if user.preferences
        else source_language
    )
    system_prompt = build_translation_prompt(
        source_language=source_language,
        explanation_language=explanation_lang,
        english_level=user.english_level,
    )
    user_prompt = f"Translate this {source_language} sentence into natural English:\n{sentence}"

    result = await gemini_client.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.4,
    )

    wbw_raw = result.get("word_by_word") or []
    word_by_word = [
        WordMeaningItem(
            source=str(item.get("source", "")),
            english=str(item.get("english", "")),
        )
        for item in wbw_raw
        if isinstance(item, dict)
    ]

    sim_raw = result.get("similar_sentences") or []
    similar_sentences = [
        SimilarSentenceItem(
            english=str(item.get("english", "")),
            native=str(item.get("native", "")),
        )
        for item in sim_raw
        if isinstance(item, dict)
    ]

    record_daily_activity(db, user_id=user.id, words_spoken_delta=len(sentence.split()))
    db.commit()

    return TranslationResponse(
        source_sentence=str(result.get("source_sentence") or sentence),
        source_language=source_language,
        natural_english=str(result.get("natural_english") or ""),
        word_by_word=word_by_word,
        sentence_structure_tip=str(result.get("sentence_structure_tip") or ""),
        similar_sentences=similar_sentences,
        pronunciation_tip=str(result.get("pronunciation_tip") or ""),
    )
