from pathlib import Path
from sqlalchemy import inspect

from app.core.database import check_db_connection, engine, init_db
from app.utils.db_backup import backup_sqlite_db, restore_sqlite_db

EXPECTED_TABLES = {
    "user_profiles",
    "learning_preferences",
    "learning_days",
    "lessons",
    "lesson_progress",
    "conversation_sessions",
    "conversation_messages",
    "sentence_corrections",
    "vocabulary",
    "user_vocabulary",
    "interview_sessions",
    "interview_answers",
    "daily_progress",
    "learning_streaks",
    "favourite_sentences",
    "app_settings",
}


def test_database_connection():
    assert check_db_connection() is True


def test_all_16_tables_created():
    init_db()
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    missing = EXPECTED_TABLES - existing_tables
    assert not missing, f"Missing tables: {missing}"


def test_sqlite_backup_and_restore(tmp_path: Path):
    db_file = tmp_path / "test_speakmate.db"
    backup_dir = tmp_path / "backups"

    import sqlite3

    with sqlite3.connect(str(db_file)) as conn:
        conn.execute("CREATE TABLE sample (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO sample (name) VALUES ('SpeakMate')")
        conn.commit()

    backup_file = backup_sqlite_db(db_file, backup_dir)
    assert backup_file.exists()

    restored_db = tmp_path / "restored.db"
    restore_sqlite_db(backup_file, restored_db)
    assert restored_db.exists()

    with sqlite3.connect(str(restored_db)) as conn:
        row = conn.execute("SELECT name FROM sample WHERE id = 1").fetchone()
        assert row == ("SpeakMate",)
