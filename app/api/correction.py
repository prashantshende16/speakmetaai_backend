from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.profile import get_active_user
from app.core.database import get_db
from app.core.gemini_client import GeminiError
from app.models.user import UserProfile
from app.schemas.correction import (
    CommonMistakeSummary,
    CorrectionCheckRequest,
    CorrectionResponse,
)
from app.services.correction_service import (
    check_sentence_with_ai,
    list_common_mistakes,
    list_correction_history,
)

router = APIRouter(tags=["Sentence Correction"])


@router.post("/correction/check", response_model=CorrectionResponse, summary="Check & correct a sentence")
async def check_sentence(
    payload: CorrectionCheckRequest,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    try:
        return await check_sentence_with_ai(
            db=db,
            user=user,
            sentence=payload.sentence.strip(),
            input_language=payload.input_language,
        )
    except GeminiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/correction/history", response_model=List[CorrectionResponse], summary="Get correction history")
def get_correction_history(user: UserProfile = Depends(get_active_user), db: Session = Depends(get_db)):
    return list_correction_history(db=db, user_id=user.id)


@router.get("/correction/common-mistakes", response_model=List[CommonMistakeSummary], summary="Get recurring mistake summary")
def get_common_mistakes(user: UserProfile = Depends(get_active_user), db: Session = Depends(get_db)):
    return list_common_mistakes(db=db, user_id=user.id)
