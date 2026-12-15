import json
from sqlalchemy.orm import Session

from app.models.learning import LearningDay, Lesson


CHAPTER_1_DAYS = [
    {
        "day_number": 1,
        "title": "Basic Introduction",
        "description": "Greetings, introducing yourself, family, and simple Q&A.",
        "objectives": [
            "Greet people naturally at any time of day",
            "Introduce your name, city, and work in full sentences",
            "Talk briefly about your family",
        ],
        "is_unlocked_by_default": True,
        "steps": [
            ("Greetings & Polite Starters", "Greetings"),
            ("Saying Your Name & Origin", "Introduction"),
            ("Talking About Your Work", "Work & Study"),
            ("Introducing Your Family", "Family"),
            ("Day 1 Speaking Mini-Test", "Day 1 Assessment"),
        ],
    },
    {
        "day_number": 2,
        "title": "Daily Routine",
        "description": "Morning routine, office commute, food, shopping, and telling time.",
        "objectives": [
            "Describe your daily morning and office routine",
            "Talk about food, groceries, and shopping",
            "Use time expressions naturally",
        ],
        "is_unlocked_by_default": False,
        "steps": [
            ("Morning & Wake-Up Routine", "Daily Routine"),
            ("Getting Ready & Commuting", "Commute"),
            ("Food & Shopping Conversations", "Shopping"),
            ("Time & Schedule Expressions", "Time"),
        ],
    },
    {
        "day_number": 3,
        "title": "Sentence Formation",
        "description": "Present, past, and future tenses with positive, negative, and question forms.",
        "objectives": [
            "Form clear present, past, and future sentences",
            "Ask everyday questions confidently",
            "Avoid common tense mix-ups",
        ],
        "is_unlocked_by_default": False,
        "steps": [
            ("Present Tense in Daily Life", "Present Tense"),
            ("Past Tense Stories", "Past Tense"),
            ("Future Plans & Goals", "Future Tense"),
            ("Positive, Negative & Questions", "Sentence Structure"),
        ],
    },
    {
        "day_number": 4,
        "title": "Normal Conversation",
        "description": "Talking with friends, meeting new people, phone calls, and polite requests.",
        "objectives": [
            "Start and continue friendly conversations",
            "Handle basic phone calls in English",
            "Make polite requests and ask for help",
        ],
        "is_unlocked_by_default": False,
        "steps": [
            ("Talking with Friends", "Social English"),
            ("Meeting Someone New", "Small Talk"),
            ("Phone Call Basics", "Phone English"),
            ("Making Polite Requests", "Requests"),
        ],
    },
    {
        "day_number": 5,
        "title": "Professional Communication",
        "description": "Office conversations, team discussions, explaining work, and project updates.",
        "objectives": [
            "Give crisp daily standup and project updates",
            "Ask colleagues for help or clarification",
            "Participate in team meetings confidently",
        ],
        "is_unlocked_by_default": False,
        "steps": [
            ("Office Small Talk & Colleagues", "Workplace"),
            ("Explaining Your Daily Work", "Work Updates"),
            ("Asking for Help & Clarifying", "Teamwork"),
            ("Meeting Communication & Deadlines", "Meetings"),
        ],
    },
    {
        "day_number": 6,
        "title": "Interview Preparation",
        "description": "Self-introduction, experience, strengths, projects, and HR questions.",
        "objectives": [
            "Answer 'Tell me about yourself' clearly",
            "Explain your projects and strengths with examples",
            "Handle HR and salary expectation questions",
        ],
        "is_unlocked_by_default": False,
        "steps": [
            ("Tell Me About Yourself", "HR Intro"),
            ("Explaining Experience & Projects", "Projects"),
            ("Strengths & Why Hire You", "Strengths"),
            ("Salary & HR Questions", "HR Round"),
        ],
    },
    {
        "day_number": 7,
        "title": "Real Conversation Test",
        "description": "15-20 minute real-world conversation, workplace & interview assessment.",
        "objectives": [
            "Sustain a multi-turn English conversation",
            "Combine general, office, and interview English",
            "Review Day 1 vs Day 7 improvement",
        ],
        "is_unlocked_by_default": False,
        "steps": [
            ("General Fluency Check", "Fluency"),
            ("Workplace Scenario Roleplay", "Workplace Roleplay"),
            ("Mock Interview Q&A", "Interview Test"),
            ("Sentence Correction Review", "Correction Review"),
            ("Final Day 7 Assessment", "Milestone Report"),
        ],
    },
]


def seed_learning_roadmap(db: Session) -> None:
    """Seed Chapter 1 (7 days, 30 structured steps) if not already present."""
    existing_count = db.query(LearningDay).count()
    if existing_count > 0:
        return

    for day_data in CHAPTER_1_DAYS:
        learning_day = LearningDay(
            day_number=day_data["day_number"],
            title=day_data["title"],
            description=day_data["description"],
            objectives_json=json.dumps(day_data["objectives"]),
            is_unlocked_by_default=day_data["is_unlocked_by_default"],
        )
        db.add(learning_day)
        db.flush()

        for idx, (step_title, topic) in enumerate(day_data["steps"], start=1):
            lesson = Lesson(
                learning_day_id=learning_day.id,
                title=step_title,
                topic=topic,
                difficulty_level="Beginner",
                content_json=json.dumps({"summary": f"Step {idx}: {step_title}"}),
                examples_json=json.dumps([]),
                mini_test_json=json.dumps([]),
                order_index=idx,
            )
            db.add(lesson)

    db.commit()
