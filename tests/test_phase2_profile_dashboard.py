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


def test_profile_requires_authentication(isolated_client):
    resp = isolated_client.get("/api/profile")
    assert resp.status_code == 401


def test_multi_user_registration_login_and_isolation(isolated_client):
    # Phone 1 registers User A
    reg_a = isolated_client.post(
        "/api/auth/register",
        json={"name": "Aarav", "email": "aarav@example.com", "password": "secret123"},
    )
    assert reg_a.status_code == 200
    token_a = reg_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    # Phone 2 registers User B
    reg_b = isolated_client.post(
        "/api/auth/register",
        json={"name": "Sneha", "email": "sneha@example.com", "password": "secret456"},
    )
    assert reg_b.status_code == 200
    token_b = reg_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # User A completes onboarding
    isolated_client.post(
        "/api/profile",
        headers=headers_a,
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

    # Verify User A and User B see only their own profiles
    prof_a = isolated_client.get("/api/profile", headers=headers_a).json()
    prof_b = isolated_client.get("/api/profile", headers=headers_b).json()
    assert prof_a["name"] == "Aarav"
    assert prof_a["onboarding_completed"] is True
    assert prof_b["name"] == "Sneha"
    assert prof_b["onboarding_completed"] is False

    # User A updates settings & checks dashboard
    put_resp = isolated_client.put(
        "/api/settings",
        headers=headers_a,
        json={"daily_practice_minutes": 30, "theme_mode": "dark"},
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["daily_practice_minutes"] == 30

    dash_a = isolated_client.get("/api/progress/dashboard", headers=headers_a).json()
    assert dash_a["user_name"] == "Aarav"
    assert dash_a["journey"]["total_steps"] == 30

    # User A logs out -> old token is rejected, then logs back in
    isolated_client.post("/api/auth/logout", headers=headers_a)
    assert isolated_client.get("/api/profile", headers=headers_a).status_code == 401

    login_a = isolated_client.post(
        "/api/auth/login",
        json={"email": "aarav@example.com", "password": "secret123"},
    )
    assert login_a.status_code == 200
    new_headers_a = {"Authorization": f"Bearer {login_a.json()['access_token']}"}
    assert isolated_client.get("/api/profile", headers=new_headers_a).json()["name"] == "Aarav"
