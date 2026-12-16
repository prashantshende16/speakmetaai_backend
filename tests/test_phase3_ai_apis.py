from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base, get_db
from app.main import app as fastapi_app
from app.services.seed_service import seed_learning_roadmap


@pytest.fixture()
def ai_client(tmp_path: Path):
    db_file = tmp_path / "phase3_test.db"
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
        reg = client.post(
            "/api/auth/register",
            json={"name": "Priya", "email": "priya@example.com", "password": "password123"},
        )
        token = reg.json()["access_token"]
        client.headers.update({"Authorization": f"Bearer {token}"})
        client.post(
            "/api/profile",
            json={
                "name": "Priya",
                "native_language": "Marathi",
                "english_level": "Beginner",
                "learning_goal": "Daily Communication",
                "daily_practice_minutes": 20,
                "preferred_explanation_language": "Marathi",
            },
        )
        yield client
    fastapi_app.dependency_overrides.clear()


def test_sentence_correction_and_common_mistakes(ai_client):
    mocked_json = {
        "original_sentence": "I am go office.",
        "corrected_sentence": "I am going to the office.",
        "native_translation": "मी ऑफिसला जात आहे.",
        "grammar_explanation": "'am go' ऐवजी 'am going to the' वापरा.",
        "mistake_type": "Tense",
        "natural_alternative": "I'm heading to the office.",
        "difficulty_level": "Beginner",
        "example_sentences": ["I am going to the market.", "She is going to school."],
        "pronunciation_tip": "Speak 'going to' smoothly.",
        "is_correct_already": False,
    }

    with patch("app.core.gemini_client.gemini_client.generate_json", new=AsyncMock(return_value=mocked_json)):
        resp = ai_client.post(
            "/api/correction/check",
            json={"sentence": "I am go office.", "input_language": "English"},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["corrected_sentence"] == "I am going to the office."
    assert data["mistake_type"] == "Tense"
    assert len(data["example_sentences"]) == 2

    hist_resp = ai_client.get("/api/correction/history")
    assert hist_resp.status_code == 200
    assert len(hist_resp.json()) == 1

    mistakes_resp = ai_client.get("/api/correction/common-mistakes")
    assert mistakes_resp.status_code == 200
    assert mistakes_resp.json()[0]["mistake_type"] == "Tense"
    assert mistakes_resp.json()[0]["count"] == 1


def test_marathi_translation_and_favourite(ai_client):
    mocked_json = {
        "source_sentence": "मला इंग्रजी शिकायचे आहे.",
        "natural_english": "I want to learn English.",
        "word_by_word": [{"source": "मला", "english": "I"}, {"source": "शिकायचे आहे", "english": "want to learn"}],
        "sentence_structure_tip": "Subject + want to + verb",
        "similar_sentences": [{"english": "I want to speak fluently.", "native": "मला अस्खलित बोलायचे आहे."}],
        "pronunciation_tip": "Stress 'learn' and 'English'.",
    }

    with patch("app.core.gemini_client.gemini_client.generate_json", new=AsyncMock(return_value=mocked_json)):
        resp = ai_client.post(
            "/api/translation",
            json={"sentence": "मला इंग्रजी शिकायचे आहे.", "source_language": "Marathi"},
        )
    assert resp.status_code == 200
    assert resp.json()["natural_english"] == "I want to learn English."

    fav_resp = ai_client.post(
        "/api/translation/favourite",
        json={
            "english_sentence": "I want to learn English.",
            "native_sentence": "मला इंग्रजी शिकायचे आहे.",
            "native_language": "Marathi",
        },
    )
    assert fav_resp.status_code == 200
    assert ai_client.get("/api/translation/favourites").json()[0]["english_sentence"] == "I want to learn English."


def test_conversation_start_message_end_and_history(ai_client):
    start_mock = {
        "ai_response": "Hi Priya! How is your day going today?",
        "native_translation": "हाय प्रिया! आजचा दिवस कसा चालला आहे?",
        "suggested_replies": ["My day is going well.", "I am busy at work today."],
    }
    turn_mock = {
        "ai_response": "Good try! You can say: I am going to the office. Where do you work?",
        "corrected_sentence": "I am going to the office.",
        "native_translation": "तुम्ही कुठे काम करता?",
        "grammar_explanation": "Use 'am going to' for present continuous.",
        "detected_mistake_type": "Tense",
        "suggested_replies": ["I work in Pune.", "I work at an IT company."],
    }

    with patch("app.core.gemini_client.gemini_client.generate_json", new=AsyncMock(return_value=start_mock)):
        start_resp = ai_client.post(
            "/api/conversation/start",
            json={"topic": "Daily Office Routine", "scenario_type": "free", "mode": "learning"},
        )
    assert start_resp.status_code == 200
    session_id = start_resp.json()["session_id"]

    with patch("app.core.gemini_client.gemini_client.generate_json", new=AsyncMock(return_value=turn_mock)):
        msg_resp = ai_client.post(
            "/api/conversation/message",
            json={"session_id": session_id, "user_message": "I am go office"},
        )
    assert msg_resp.status_code == 200
    assert msg_resp.json()["corrected_sentence"] == "I am going to the office."
    assert msg_resp.json()["detected_mistake_type"] == "Tense"
    assert msg_resp.json()["suggested_replies"] == ["I work in Pune.", "I work at an IT company."]

    end_resp = ai_client.post(
        "/api/conversation/end",
        json={"session_id": session_id, "duration_seconds": 180},
    )
    assert end_resp.status_code == 200
    assert end_resp.json()["duration_seconds"] == 180

    history_resp = ai_client.get("/api/conversation/history")
    assert history_resp.status_code == 200
    assert len(history_resp.json()) == 1
    assert len(history_resp.json()[0]["messages"]) == 3
