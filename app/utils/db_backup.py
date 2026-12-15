from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Optional


def backup_sqlite_db(db_path: Path, backup_dir: Path) -> Path:
    """Create a consistent timestamped backup of the SQLite database."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database file not found: {db_path}")

    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"speakmate_backup_{timestamp}.db"

    with sqlite3.connect(str(db_path)) as src_conn:
        with sqlite3.connect(str(backup_path)) as dst_conn:
            src_conn.backup(dst_conn)

    return backup_path


def restore_sqlite_db(backup_path: Path, db_path: Path) -> None:
    """Restore the SQLite database from a backup file."""
    if not backup_path.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(backup_path)) as src_conn:
        with sqlite3.connect(str(db_path)) as dst_conn:
            src_conn.backup(dst_conn)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="SpeakMate AI SQLite Backup & Restore")
    parser.add_argument("action", choices=["backup", "restore"])
    parser.add_argument("--db", default="../database/speakmate.db", help="Path to SQLite DB")
    parser.add_argument("--backup-dir", default="../database/backups", help="Backup directory")
    parser.add_argument("--file", default="", help="Backup file path (for restore)")
    args = parser.parse_args()

    db_file = Path(args.db).resolve()
    if args.action == "backup":
        out = backup_sqlite_db(db_file, Path(args.backup_dir).resolve())
        print(f"Backup created: {out}")
    else:
        if not args.file:
            raise SystemExit("--file is required for restore")
        restore_sqlite_db(Path(args.file).resolve(), db_file)
        print(f"Database restored from: {args.file}")
