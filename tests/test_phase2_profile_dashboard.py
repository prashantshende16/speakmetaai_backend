from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as fastapi_app
from app.services.seed_service import seed_learning_roadmap


@pytest.fixture()
def isolated_client(tmp_path: Path):
    db_file = tmp_path / "phase2_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    with TestingSession() as db:
        seed_learning_roadmap(db)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    with TestClient(fastapi_app) as client:
        yield client
    fastapi_app.dependency_overrides.clear()


def test_profile_not_found_before_onboarding(isolated_client):
    resp = isolated_client.get("/api/profile")
    assert resp.status_code == 404


def test_onboarding_profile_settings_and_dashboard_flow(isolated_client):
    # 1. Create profile during onboarding
    create_resp = isolated_client.post(
        "/api/profile",
        json={
            "name": "Aarav",
            "native_language": "Marathi",
            "english_level": "Beginner",
            "learning_goal": "Office Communication",
            "daily_practice_minutes": 20,
            "preferred_ai_voice": "en-IN-female",
            "preferred_explanation_language": "Marathi",
        },
    )
    assert create_resp.status_code == 200
    profile = create_resp.json()
    assert profile["name"] == "Aarav"
    assert profile["native_language"] == "Marathi"
    assert profile["onboarding_completed"] is True
    assert profile["preferences"]["preferred_explanation_language"] == "Marathi"

    # 2. Fetch profile
    get_resp = isolated_client.get("/api/profile")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Aarav"

    # 3. Update settings
    put_resp = isolated_client.put(
        "/api/settings",
        json={
            "daily_practice_minutes": 30,
            "native_language": "Hindi",
            "preferred_explanation_language": "Hindi",
            "theme_mode": "dark",
        },
    )
    assert put_resp.status_code == 200
    updated = put_resp.json()
    assert updated["daily_practice_minutes"] == 30
    assert updated["native_language"] == "Hindi"
    assert updated["theme_mode"] == "dark"

    # 4. Fetch dashboard & verify 7-day / 30-step roadmap
    dash_resp = isolated_client.get("/api/progress/dashboard")
    assert dash_resp.status_code == 200
    dash = dash_resp.json()
    assert dash["user_name"] == "Aarav"
    assert dash["daily_goal_minutes"] == 30
    assert dash["journey"]["chapter_number"] == 1
    assert dash["journey"]["total_days"] == 7
    assert dash["journey"]["total_steps"] == 30
    assert dash["journey"]["completed_steps"] == 0
    assert dash["journey"]["remaining_steps"] == 30
    assert len(dash["roadmap_days"]) == 7
    assert dash["roadmap_days"][0]["is_unlocked"] is True
    assert dash["roadmap_days"][1]["is_unlocked"] is False
