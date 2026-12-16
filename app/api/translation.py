from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.profile import get_active_user
from app.core.database import get_db
from app.core.gemini_client import GeminiError
from app.models.learning import FavouriteSentence
from app.models.user import UserProfile
from app.schemas.translation import (
    FavouriteSentenceOut,
    FavouriteSentenceRequest,
    TranslationRequest,
    TranslationResponse,
)
from app.services.translation_service import translate_to_natural_english

router = APIRouter(tags=["Translation"])


@router.post("/translation", response_model=TranslationResponse, summary="Translate Marathi or Hindi to natural English")
async def translate_sentence(
    payload: TranslationRequest,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    try:
        return await translate_to_natural_english(
            db=db,
            user=user,
            sentence=payload.sentence.strip(),
            source_language=payload.source_language,
        )
    except GeminiError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/translation/favourite", response_model=FavouriteSentenceOut, summary="Save a sentence to favourites")
def save_favourite_sentence(
    payload: FavouriteSentenceRequest,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    fav = FavouriteSentence(
        user_id=user.id,
        english_sentence=payload.english_sentence.strip(),
        native_sentence=payload.native_sentence.strip(),
        native_language=payload.native_language,
        source_module=payload.source_module,
    )
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return fav


@router.get("/translation/favourites", response_model=List[FavouriteSentenceOut], summary="List favourite sentences")
def get_favourite_sentences(user: UserProfile = Depends(get_active_user), db: Session = Depends(get_db)):
    return (
        db.query(FavouriteSentence)
        .filter(FavouriteSentence.user_id == user.id)
        .order_by(FavouriteSentence.id.desc())
        .all()
    )
