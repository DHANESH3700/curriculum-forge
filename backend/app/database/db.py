import sqlite3
from pathlib import Path
from flask import current_app, g

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Create a SQLite connection with Row factory and foreign key enforcement."""
    target = db_path or current_app.config["DATABASE_PATH"]
    conn = sqlite3.connect(target, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def get_db() -> sqlite3.Connection:
    """Get request-scoped SQLite connection."""
    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(error=None) -> None:
    """Close request-scoped SQLite connection."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path: str | None = None) -> None:
    """Initialize SQLite tables from schema.sql."""
    target = db_path or current_app.config["DATABASE_PATH"]
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection(target)
    try:
        conn.executescript(schema_sql)
        for table, column, definition in (
            ("courses", "schedule_settings_json", "TEXT NOT NULL DEFAULT '{}'"),
            ("semesters", "schedule_json", "TEXT NOT NULL DEFAULT '{}'"),
        ):
            columns = {
                row["name"] for row in conn.execute(f"PRAGMA table_info({table})")
            }
            if column not in columns:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
        conn.commit()
    finally:
        conn.close()


def log_activity(user_id: int, action_type: str, description: str) -> None:
    """Record an audit/activity entry for the user dashboard."""
    db = get_db()
    db.execute(
        "INSERT INTO activity_logs (user_id, action_type, description) VALUES (?, ?, ?)",
        (user_id, action_type, description),
    )
    db.commit()
