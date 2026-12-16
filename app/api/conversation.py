from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.api.profile import get_active_user
from app.core.database import get_db
from app.core.gemini_client import GeminiError
from app.models.conversation import ConversationSession
from app.models.user import UserProfile
from app.schemas.conversation import (
    ConversationEndRequest,
    ConversationMessageRequest,
    ConversationSessionOut,
    ConversationStartRequest,
    ConversationTurnResponse,
)
from app.services.ai_conversation_service import (
    end_conversation_session,
    send_conversation_turn,
    start_conversation_session,
)

router = APIRouter(tags=["Conversation"])


@router.post("/conversation/start", response_model=ConversationTurnResponse, summary="Start an AI speaking session")
async def start_conversation(
    payload: ConversationStartRequest,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    try:
        return await start_conversation_session(
            db=db,
            user=user,
            topic=payload.topic.strip(),
            scenario_type=payload.scenario_type.strip(),
            mode=payload.mode,
        )
    except GeminiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/conversation/message", response_model=ConversationTurnResponse, summary="Send a message in an active session")
async def post_conversation_message(
    payload: ConversationMessageRequest,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    try:
        return await send_conversation_turn(
            db=db,
            user=user,
            session_id=payload.session_id,
            user_message=payload.user_message.strip(),
            mode_override=payload.mode,
        )
    except GeminiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/conversation/end", response_model=ConversationSessionOut, summary="End an active conversation session")
def end_conversation(
    payload: ConversationEndRequest,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    return end_conversation_session(
        db=db,
        user_id=user.id,
        session_id=payload.session_id,
        duration_seconds=payload.duration_seconds,
    )


@router.get("/conversation/history", response_model=List[ConversationSessionOut], summary="List past conversation sessions")
def get_conversation_history(
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ConversationSession)
        .options(joinedload(ConversationSession.messages))
        .filter(ConversationSession.user_id == user.id)
        .order_by(ConversationSession.id.desc())
        .limit(25)
        .all()
    )


@router.get("/conversation/{session_id}", response_model=ConversationSessionOut, summary="Get one conversation session")
def get_conversation_detail(
    session_id: int,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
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
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
    return session
