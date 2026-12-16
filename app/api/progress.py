from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.api.profile import get_active_user
from app.core.database import get_db
from app.models.conversation import ConversationSession, SentenceCorrection
from app.models.learning import LearningDay, LessonProgress, UserVocabulary
from app.models.progress import DailyProgress, LearningStreak
from app.models.user import UserProfile
from app.schemas.progress import DashboardResponse, JourneySummary, RoadmapDaySummary
from app.services.seed_service import seed_learning_roadmap

router = APIRouter(tags=["Progress"])


@router.get("/progress/dashboard", response_model=DashboardResponse, summary="Get home dashboard metrics")
def get_dashboard(user: UserProfile = Depends(get_active_user), db: Session = Depends(get_db)):
    seed_learning_roadmap(db)

    today = date.today()
    today_row = (
        db.query(DailyProgress)
        .filter(DailyProgress.user_id == user.id, DailyProgress.practice_date == today)
        .first()
    )
    today_minutes = today_row.speaking_minutes if today_row else 0

    streak_row = db.query(LearningStreak).filter(LearningStreak.user_id == user.id).first()
    current_streak = streak_row.current_streak_days if streak_row else 0
    longest_streak = streak_row.longest_streak_days if streak_row else 0

    week_start = today - timedelta(days=6)
    weekly_minutes = (
        db.query(func.coalesce(func.sum(DailyProgress.speaking_minutes), 0))
        .filter(
            DailyProgress.user_id == user.id,
            DailyProgress.practice_date >= week_start,
            DailyProgress.practice_date <= today,
        )
        .scalar()
        or 0
    )
    weekly_goal = max(user.daily_practice_minutes * 7, 1)
    weekly_progress_percent = round(min((weekly_minutes / weekly_goal) * 100.0, 100.0), 1)

    total_conversations = (
        db.query(ConversationSession).filter(ConversationSession.user_id == user.id).count()
    )
    common_mistakes_count = (
        db.query(SentenceCorrection)
        .filter(
            SentenceCorrection.user_id == user.id,
            SentenceCorrection.is_correct_already.is_(False),
        )
        .count()
    )
    words_learned = (
        db.query(UserVocabulary)
        .filter(UserVocabulary.user_id == user.id, UserVocabulary.is_learned.is_(True))
        .count()
    )

    completed_lesson_ids = {
        row.lesson_id
        for row in db.query(LessonProgress)
        .filter(LessonProgress.user_id == user.id, LessonProgress.is_completed.is_(True))
        .all()
    }

    days = (
        db.query(LearningDay)
        .options(joinedload(LearningDay.lessons))
        .order_by(LearningDay.day_number.asc())
        .all()
    )

    total_steps = 0
    completed_steps = 0
    current_day = 1
    next_step_title = "Greetings & Polite Starters"
    next_lesson_id = None
    found_next = False
    roadmap_days = []

    previous_day_completed = True
    for day in days:
        sorted_lessons = sorted(day.lessons, key=lambda l: l.order_index)
        day_total = len(sorted_lessons)
        day_completed = sum(1 for l in sorted_lessons if l.id in completed_lesson_ids)
        total_steps += day_total
        completed_steps += day_completed

        is_unlocked = day.is_unlocked_by_default or previous_day_completed
        roadmap_days.append(
            RoadmapDaySummary(
                day_number=day.day_number,
                title=day.title,
                description=day.description,
                total_steps=day_total,
                completed_steps=day_completed,
                is_unlocked=is_unlocked,
            )
        )

        if not found_next:
            for lesson in sorted_lessons:
                if lesson.id not in completed_lesson_ids:
                    current_day = day.day_number
                    next_step_title = lesson.title
                    next_lesson_id = lesson.id
                    found_next = True
                    break

        previous_day_completed = day_total > 0 and day_completed == day_total

    if not found_next and days:
        current_day = days[-1].day_number
        next_step_title = "Chapter 1 Completed! Ready for Review"

    journey = JourneySummary(
        chapter_number=1,
        chapter_title="Chapter 1: 7-Day English Foundation",
        current_day=current_day,
        total_days=len(days),
        completed_steps=completed_steps,
        total_steps=total_steps,
        remaining_steps=max(total_steps - completed_steps, 0),
        next_step_title=next_step_title,
        next_lesson_id=next_lesson_id,
    )

    return DashboardResponse(
        user_name=user.name,
        native_language=user.native_language,
        english_level=user.english_level,
        learning_goal=user.learning_goal,
        daily_goal_minutes=user.daily_practice_minutes,
        today_minutes=today_minutes,
        current_streak_days=current_streak,
        longest_streak_days=longest_streak,
        weekly_progress_percent=weekly_progress_percent,
        total_conversations=total_conversations,
        common_mistakes_count=common_mistakes_count,
        words_learned=words_learned,
        journey=journey,
        roadmap_days=roadmap_days,
    )
