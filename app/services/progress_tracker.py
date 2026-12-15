from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.models.progress import DailyProgress, LearningStreak


def record_daily_activity(
    db: Session,
    user_id: int,
    speaking_minutes: int = 0,
    sessions_delta: int = 0,
    words_spoken_delta: int = 0,
    sentences_corrected_delta: int = 0,
) -> None:
    """Update daily_progress and learning_streaks for today."""
    today = date.today()
    row = (
        db.query(DailyProgress)
        .filter(DailyProgress.user_id == user_id, DailyProgress.practice_date == today)
        .first()
    )
    if row is None:
        row = DailyProgress(
            user_id=user_id,
            practice_date=today,
            speaking_minutes=0,
            sessions_count=0,
            words_spoken=0,
            words_learned=0,
            sentences_corrected=0,
            grammar_accuracy=0.0,
        )
        db.add(row)

    row.speaking_minutes += max(speaking_minutes, 0)
    row.sessions_count += max(sessions_delta, 0)
    row.words_spoken += max(words_spoken_delta, 0)
    row.sentences_corrected += max(sentences_corrected_delta, 0)

    streak = db.query(LearningStreak).filter(LearningStreak.user_id == user_id).first()
    if streak is None:
        streak = LearningStreak(
            user_id=user_id,
            current_streak_days=1,
            longest_streak_days=1,
            last_practice_date=today,
        )
        db.add(streak)
    elif streak.last_practice_date != today:
        if streak.last_practice_date == today - timedelta(days=1):
            streak.current_streak_days += 1
        else:
            streak.current_streak_days = 1
        if streak.current_streak_days > streak.longest_streak_days:
            streak.longest_streak_days = streak.current_streak_days
        streak.last_practice_date = today
