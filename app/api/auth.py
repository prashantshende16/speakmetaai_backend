import hashlib
import hmac
import secrets
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.progress import LearningStreak
from app.models.user import LearningPreference, UserProfile
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest

router = APIRouter(tags=["Auth"])


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


@router.post("/auth/register", response_model=AuthResponse, summary="Register a new learner account")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    existing = db.query(UserProfile).filter(UserProfile.email == normalized_email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email/username already exists. Please sign in.",
        )

    token = secrets.token_urlsafe(32)
    user = UserProfile(
        name=payload.name.strip(),
        email=normalized_email,
        password_hash=_hash_password(payload.password),
        auth_token=token,
        native_language="Marathi",
        english_level="Beginner",
        learning_goal="Daily Communication",
        daily_practice_minutes=20,
        onboarding_completed=False,
    )
    db.add(user)
    db.flush()

    db.add(LearningPreference(user_id=user.id))
    db.add(LearningStreak(user_id=user.id, current_streak_days=0, longest_streak_days=0))
    db.commit()

    user = (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .filter(UserProfile.id == user.id)
        .first()
    )
    return AuthResponse(access_token=token, user=user)


@router.post("/auth/login", response_model=AuthResponse, summary="Sign in to an existing learner account")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    normalized_email = payload.email.strip().lower()
    user = (
        db.query(UserProfile)
        .options(joinedload(UserProfile.preferences))
        .filter(UserProfile.email == normalized_email)
        .first()
    )
    if user is None or not user.password_hash or not _verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/username or password.",
        )

    token = secrets.token_urlsafe(32)
    user.auth_token = token
    db.commit()
    db.refresh(user)
    return AuthResponse(access_token=token, user=user)


@router.post("/auth/logout", summary="Log out current session")
def logout(authorization: str = Header(default=""), db: Session = Depends(get_db)):
    if authorization.startswith("Bearer "):
        token = authorization[7:].strip()
        user = db.query(UserProfile).filter(UserProfile.auth_token == token).first()
        if user is not None:
            user.auth_token = None
            db.commit()
    return {"status": "logged_out"}
