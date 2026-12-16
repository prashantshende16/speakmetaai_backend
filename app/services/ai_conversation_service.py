from datetime import datetime, timezone
from typing import Dict, List, Optional
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.gemini_client import gemini_client
from app.models.conversation import (
    ConversationMessage,
    ConversationSession,
    SentenceCorrection,
)
from app.models.user import UserProfile
from app.prompts.english_teacher import build_teacher_system_prompt
from app.schemas.conversation import ConversationTurnResponse
from app.services.progress_tracker import record_daily_activity


def _get_recurring_mistakes(db: Session, user_id: int) -> List[str]:
    rows = (
        db.query(SentenceCorrection.mistake_type)
        .filter(
            SentenceCorrection.user_id == user_id,
            SentenceCorrection.is_correct_already.is_(False),
            SentenceCorrection.mistake_type != "None",
        )
        .order_by(SentenceCorrection.id.desc())
        .limit(10)
        .all()
    )
    seen = []
    for (mtype,) in rows:
        if mtype and mtype not in seen:
            seen.append(mtype)
    return seen[:4]


async def start_conversation_session(
    db: Session,
    user: UserProfile,
    topic: str,
    scenario_type: str,
    mode: str,
) -> ConversationTurnResponse:
    session = ConversationSession(
        user_id=user.id,
        topic=topic,
        scenario_type=scenario_type,
        mode=mode,
        difficulty_level=user.english_level,
    )
    db.add(session)
    db.flush()

    explanation_lang = (
        user.preferences.preferred_explanation_language
        if user.preferences
        else user.native_language
    )
    system_prompt = build_teacher_system_prompt(
        user_name=user.name,
        native_language=user.native_language,
        explanation_language=explanation_lang,
        english_level=user.english_level,
        learning_goal=user.learning_goal,
        topic=topic,
        mode=mode,
        recurring_mistakes=_get_recurring_mistakes(db, user.id),
    )

    starter_prompt = (
        f"Start a friendly English speaking practice session with {user.name} on the topic '{topic}'. "
        f"Greet them warmly and ask one easy opening question."
    )
    result = await gemini_client.generate_json(
        system_prompt=system_prompt,
        user_prompt=starter_prompt,
        temperature=0.7,
    )

    ai_text = str(result.get("ai_response") or f"Hello {user.name}! How are you doing today?")
    native_tr = result.get("native_translation")
    raw_suggestions = result.get("suggested_replies") or []
    suggested_replies = [str(s) for s in raw_suggestions if str(s).strip()][:3]

    ai_msg = ConversationMessage(
        session_id=session.id,
        sender="ai",
        message_text=ai_text,
        native_translation=str(native_tr) if native_tr else None,
    )
    db.add(ai_msg)
    record_daily_activity(db, user_id=user.id, sessions_delta=1)
    db.commit()

    return ConversationTurnResponse(
        session_id=session.id,
        ai_response=ai_text,
        corrected_sentence=None,
        native_translation=str(native_tr) if native_tr else None,
        grammar_explanation=None,
        detected_mistake_type="None",
        suggested_replies=suggested_replies,
        total_words_spoken=0,
    )


async def send_conversation_turn(
    db: Session,
    user: UserProfile,
    session_id: int,
    user_message: str,
    mode_override: Optional[str] = None,
) -> ConversationTurnResponse:
    session = (
        db.query(ConversationSession)
        .options(joinedload(ConversationSession.messages))
        .filter(
            ConversationSession.id == session_id,
            ConversationSession.user_id == user.id,
        )
        .first()
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation session not found.",
        )

    active_mode = mode_override or session.mode
    if mode_override and mode_override != session.mode:
        session.mode = mode_override

    history: List[Dict[str, str]] = []
    for msg in sorted(session.messages, key=lambda m: m.id)[-12:]:
        history.append(
            {
                "role": "user" if msg.sender == "user" else "model",
                "text": msg.message_text,
            }
        )

    explanation_lang = (
        user.preferences.preferred_explanation_language
        if user.preferences
        else user.native_language
    )
    system_prompt = build_teacher_system_prompt(
        user_name=user.name,
        native_language=user.native_language,
        explanation_language=explanation_lang,
        english_level=user.english_level,
        learning_goal=user.learning_goal,
        topic=session.topic,
        mode=active_mode,
        recurring_mistakes=_get_recurring_mistakes(db, user.id),
    )

    result = await gemini_client.generate_json(
        system_prompt=system_prompt,
        user_prompt=user_message,
        history=history,
        temperature=0.6,
    )

    ai_text = str(result.get("ai_response") or "That is great! Could you tell me a bit more?")
    corrected = result.get("corrected_sentence")
    native_tr = result.get("native_translation")
    grammar_exp = result.get("grammar_explanation")
    mistake_type = str(result.get("detected_mistake_type") or "None")
    raw_suggestions = result.get("suggested_replies") or []
    suggested_replies = [str(s) for s in raw_suggestions if str(s).strip()][:3]

    word_count = len(user_message.split())
    session.total_words_spoken += word_count

    user_msg_row = ConversationMessage(
        session_id=session.id,
        sender="user",
        message_text=user_message,
        corrected_text=str(corrected) if corrected else None,
        grammar_explanation=str(grammar_exp) if grammar_exp else None,
    )
    ai_msg_row = ConversationMessage(
        session_id=session.id,
        sender="ai",
        message_text=ai_text,
        native_translation=str(native_tr) if native_tr else None,
    )
    db.add(user_msg_row)
    db.add(ai_msg_row)

    if corrected and mistake_type != "None":
        db.add(
            SentenceCorrection(
                user_id=user.id,
                original_sentence=user_message,
                corrected_sentence=str(corrected),
                native_translation=str(native_tr or ""),
                grammar_explanation=str(grammar_exp or ""),
                mistake_type=mistake_type,
                natural_alternative=str(corrected),
                difficulty_level=user.english_level,
                example_sentences_json="[]",
                pronunciation_tip="",
                is_correct_already=False,
            )
        )

    record_daily_activity(
        db,
        user_id=user.id,
        words_spoken_delta=word_count,
        sentences_corrected_delta=1 if (corrected and mistake_type != "None") else 0,
    )
    db.commit()

    return ConversationTurnResponse(
        session_id=session.id,
        ai_response=ai_text,
        corrected_sentence=str(corrected) if corrected else None,
        native_translation=str(native_tr) if native_tr else None,
        grammar_explanation=str(grammar_exp) if grammar_exp else None,
        detected_mistake_type=mistake_type,
        suggested_replies=suggested_replies,
        total_words_spoken=session.total_words_spoken,
    )


def end_conversation_session(
    db: Session,
    user_id: int,
    session_id: int,
    duration_seconds: int,
) -> ConversationSession:
    session = (
        db.query(ConversationSession)
        .options(joinedload(ConversationSession.messages))
        .filter(
            ConversationSession.id == session_id,
            ConversationSession.user_id == user_id,
        )
        .first()
    )
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation session not found.",
        )

    session.duration_seconds = duration_seconds
    session.ended_at = datetime.now(timezone.utc)
    minutes = max(1, round(duration_seconds / 60)) if duration_seconds > 0 else 0
    if minutes > 0:
        record_daily_activity(db, user_id=user_id, speaking_minutes=minutes)
    db.commit()
    db.refresh(session)
    return session
