from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.progress import LearningStreak
from app.models.user import LearningPreference, UserProfile
from app.schemas.profile import ProfileCreateUpdate, ProfileResponse

router = APIRouter(tags=["Profile"])


def get_active_user(db: Session) -> UserProfile:
    user = (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .order_by(UserProfile.id.asc())
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found. Please complete onboarding first.",
        )
    return user


@router.get("/profile", response_model=ProfileResponse, summary="Get active user profile")
def get_profile(db: Session = Depends(get_db)):
    """Retrieve the learner's profile and learning preferences."""
    return get_active_user(db)


@router.post("/profile", response_model=ProfileResponse, summary="Create or update user profile")
def create_or_update_profile(payload: ProfileCreateUpdate, db: Session = Depends(get_db)):
    """Create or update the learner's onboarding profile and preferences."""
    user = (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .order_by(UserProfile.id.asc())
        .first()
    )

    if user is None:
        user = UserProfile(
            name=payload.name.strip(),
            native_language=payload.native_language,
            english_level=payload.english_level,
            learning_goal=payload.learning_goal,
            daily_practice_minutes=payload.daily_practice_minutes,
            onboarding_completed=True,
        )
        db.add(user)
        db.flush()

        pref = LearningPreference(
            user_id=user.id,
            preferred_ai_voice=payload.preferred_ai_voice,
            preferred_explanation_language=payload.preferred_explanation_language,
            speech_rate=payload.speech_rate,
            auto_speak_ai=payload.auto_speak_ai,
            default_conversation_mode=payload.default_conversation_mode,
        )
        db.add(pref)

        streak = LearningStreak(user_id=user.id, current_streak_days=0, longest_streak_days=0)
        db.add(streak)
    else:
        user.name = payload.name.strip()
        user.native_language = payload.native_language
        user.english_level = payload.english_level
        user.learning_goal = payload.learning_goal
        user.daily_practice_minutes = payload.daily_practice_minutes
        user.onboarding_completed = True

        if user.preferences is None:
            user.preferences = LearningPreference(user_id=user.id)

        user.preferences.preferred_ai_voice = payload.preferred_ai_voice
        user.preferences.preferred_explanation_language = payload.preferred_explanation_language
        user.preferences.speech_rate = payload.speech_rate
        user.preferences.auto_speak_ai = payload.auto_speak_ai
        user.preferences.default_conversation_mode = payload.default_conversation_mode

    db.commit()
    db.refresh(user)
    return (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .filter(UserProfile.id == user.id)
        .first()
    )
