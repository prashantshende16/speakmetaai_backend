import json
from typing import List
from sqlalchemy.orm import Session

from app.core.gemini_client import gemini_client
from app.models.conversation import SentenceCorrection
from app.models.user import UserProfile
from app.prompts.correction import build_correction_prompt
from app.schemas.correction import CommonMistakeSummary, CorrectionResponse
from app.services.progress_tracker import record_daily_activity


async def check_sentence_with_ai(
    db: Session,
    user: UserProfile,
    sentence: str,
    input_language: str,
) -> CorrectionResponse:
    explanation_lang = (
        user.preferences.preferred_explanation_language
        if user.preferences
        else user.native_language
    )
    system_prompt = build_correction_prompt(
        native_language=user.native_language,
        explanation_language=explanation_lang,
        english_level=user.english_level,
    )
    user_prompt = f"Input language hint: {input_language}\nSentence: {sentence}"

    result = await gemini_client.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        temperature=0.3,
    )

    examples = result.get("example_sentences") or []
    if not isinstance(examples, list):
        examples = [str(examples)]
    examples = [str(x) for x in examples][:3]

    is_correct = bool(result.get("is_correct_already", False))
    mistake_type = str(result.get("mistake_type") or ("None" if is_correct else "Grammar"))
    corrected = str(result.get("corrected_sentence") or sentence)

    row = SentenceCorrection(
        user_id=user.id,
        original_sentence=sentence,
        corrected_sentence=corrected,
        native_translation=str(result.get("native_translation") or ""),
        grammar_explanation=str(result.get("grammar_explanation") or ""),
        mistake_type=mistake_type,
        natural_alternative=str(result.get("natural_alternative") or corrected),
        difficulty_level=str(result.get("difficulty_level") or user.english_level),
        example_sentences_json=json.dumps(examples),
        pronunciation_tip=str(result.get("pronunciation_tip") or ""),
        is_correct_already=is_correct,
    )
    db.add(row)
    record_daily_activity(
        db,
        user_id=user.id,
        words_spoken_delta=len(sentence.split()),
        sentences_corrected_delta=0 if is_correct else 1,
    )
    db.commit()
    db.refresh(row)

    return _to_response(row)


def list_correction_history(db: Session, user_id: int, limit: int = 30) -> List[CorrectionResponse]:
    rows = (
        db.query(SentenceCorrection)
        .filter(SentenceCorrection.user_id == user_id)
        .order_by(SentenceCorrection.id.desc())
        .limit(limit)
        .all()
    )
    return [_to_response(r) for r in rows]


def list_common_mistakes(db: Session, user_id: int) -> List[CommonMistakeSummary]:
    rows = (
        db.query(SentenceCorrection)
        .filter(
            SentenceCorrection.user_id == user_id,
            SentenceCorrection.is_correct_already.is_(False),
            SentenceCorrection.mistake_type != "None",
        )
        .order_by(SentenceCorrection.id.desc())
        .all()
    )
    grouped = {}
    for r in rows:
        if r.mistake_type not in grouped:
            grouped[r.mistake_type] = {
                "count": 0,
                "latest_example": r.original_sentence,
                "latest_correction": r.corrected_sentence,
            }
        grouped[r.mistake_type]["count"] += 1

    summaries = [
        CommonMistakeSummary(
            mistake_type=mtype,
            count=data["count"],
            latest_example=data["latest_example"],
            latest_correction=data["latest_correction"],
        )
        for mtype, data in grouped.items()
    ]
    summaries.sort(key=lambda item: item.count, reverse=True)
    return summaries


def _to_response(row: SentenceCorrection) -> CorrectionResponse:
    try:
        examples = json.loads(row.example_sentences_json)
    except Exception:
        examples = []
    return CorrectionResponse(
        id=row.id,
        original_sentence=row.original_sentence,
        corrected_sentence=row.corrected_sentence,
        native_translation=row.native_translation,
        grammar_explanation=row.grammar_explanation,
        mistake_type=row.mistake_type,
        natural_alternative=row.natural_alternative,
        difficulty_level=row.difficulty_level,
        example_sentences=examples,
        pronunciation_tip=row.pronunciation_tip,
        is_correct_already=row.is_correct_already,
        created_at=row.created_at,
    )
