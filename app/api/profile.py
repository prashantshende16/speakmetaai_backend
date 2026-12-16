from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.progress import LearningStreak
from app.models.user import LearningPreference, UserProfile
from app.schemas.profile import ProfileCreateUpdate, ProfileResponse

router = APIRouter(tags=["Profile"])


def get_active_user(
    db: Session = Depends(get_db),
    authorization: str = Header(default=""),
) -> UserProfile:
    """Resolve the authenticated learner from the Bearer token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in or create an account.",
        )

    token = authorization[7:].strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    user = (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .filter(UserProfile.auth_token == token)
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid. Please sign in again.",
        )
    return user


@router.get("/profile", response_model=ProfileResponse, summary="Get active user profile")
def get_profile(user: UserProfile = Depends(get_active_user)):
    """Retrieve the authenticated learner's profile and learning preferences."""
    return user


@router.post("/profile", response_model=ProfileResponse, summary="Update authenticated user's onboarding profile")
def create_or_update_profile(
    payload: ProfileCreateUpdate,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated learner's onboarding profile and preferences."""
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

    if db.query(LearningStreak).filter(LearningStreak.user_id == user.id).first() is None:
        db.add(LearningStreak(user_id=user.id, current_streak_days=0, longest_streak_days=0))

    db.commit()
    db.refresh(user)
    return (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .filter(UserProfile.id == user.id)
        .first()
    )
