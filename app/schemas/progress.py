from typing import List, Optional
from pydantic import BaseModel


class JourneySummary(BaseModel):
    chapter_number: int
    chapter_title: str
    current_day: int
    total_days: int
    completed_steps: int
    total_steps: int
    remaining_steps: int
    next_step_title: str
    next_lesson_id: Optional[int] = None


class RoadmapDaySummary(BaseModel):
    day_number: int
    title: str
    description: str
    total_steps: int
    completed_steps: int
    is_unlocked: bool


class DashboardResponse(BaseModel):
    user_name: str
    native_language: str
    english_level: str
    learning_goal: str
    daily_goal_minutes: int
    today_minutes: int
    current_streak_days: int
    longest_streak_days: int
    weekly_progress_percent: float
    total_conversations: int
    common_mistakes_count: int
    words_learned: int
    journey: JourneySummary
    roadmap_days: List[RoadmapDaySummary]
