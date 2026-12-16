from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.profile import get_active_user
from app.core.database import get_db
from app.models.user import AppSetting, LearningPreference, UserProfile
from app.schemas.settings import SettingsResponse, SettingsUpdate

router = APIRouter(tags=["Settings"])


def _get_theme_mode(db: Session) -> str:
    setting = db.query(AppSetting).filter(AppSetting.setting_key == "theme_mode").first()
    return setting.setting_value if setting else "system"


def _build_settings_response(user, db: Session) -> SettingsResponse:
    pref = user.preferences
    return SettingsResponse(
        native_language=user.native_language,
        english_level=user.english_level,
        learning_goal=user.learning_goal,
        daily_practice_minutes=user.daily_practice_minutes,
        preferred_ai_voice=pref.preferred_ai_voice if pref else "en-IN-default",
        preferred_explanation_language=pref.preferred_explanation_language if pref else user.native_language,
        speech_rate=pref.speech_rate if pref else "normal",
        auto_speak_ai=pref.auto_speak_ai if pref else True,
        default_conversation_mode=pref.default_conversation_mode if pref else "voice",
        theme_mode=_get_theme_mode(db),
    )


@router.get("/settings", response_model=SettingsResponse, summary="Get user learning settings")
def get_settings(user: UserProfile = Depends(get_active_user), db: Session = Depends(get_db)):
    return _build_settings_response(user, db)


@router.put("/settings", response_model=SettingsResponse, summary="Update user learning settings")
def update_settings(
    payload: SettingsUpdate,
    user: UserProfile = Depends(get_active_user),
    db: Session = Depends(get_db),
):
    if user.preferences is None:
        user.preferences = LearningPreference(user_id=user.id)

    if payload.native_language is not None:
        user.native_language = payload.native_language
    if payload.english_level is not None:
        user.english_level = payload.english_level
    if payload.learning_goal is not None:
        user.learning_goal = payload.learning_goal
    if payload.daily_practice_minutes is not None:
        user.daily_practice_minutes = payload.daily_practice_minutes

    if payload.preferred_ai_voice is not None:
        user.preferences.preferred_ai_voice = payload.preferred_ai_voice
    if payload.preferred_explanation_language is not None:
        user.preferences.preferred_explanation_language = payload.preferred_explanation_language
    if payload.speech_rate is not None:
        user.preferences.speech_rate = payload.speech_rate
    if payload.auto_speak_ai is not None:
        user.preferences.auto_speak_ai = payload.auto_speak_ai
    if payload.default_conversation_mode is not None:
        user.preferences.default_conversation_mode = payload.default_conversation_mode

    if payload.theme_mode is not None:
        theme_row = db.query(AppSetting).filter(AppSetting.setting_key == "theme_mode").first()
        if theme_row is None:
            db.add(AppSetting(user_id=user.id, setting_key="theme_mode", setting_value=payload.theme_mode))
        else:
            theme_row.setting_value = payload.theme_mode

    db.commit()
    db.refresh(user)
    return _build_settings_response(user, db)
