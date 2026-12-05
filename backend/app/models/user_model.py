from app.database.db import get_db


def create_user(full_name: str, email: str, password_hash: str, institution: str = "") -> dict:
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO users (full_name, email, password_hash, institution)
        VALUES (?, ?, ?, ?)
        """,
        (full_name, email.lower(), password_hash, institution),
    )
    db.commit()
    return get_user_by_id(cursor.lastrowid)


def get_user_by_email(email: str) -> dict | None:
    db = get_db()
    row = db.execute(
        "SELECT * FROM users WHERE email = ?",
        (email.lower(),),
    ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int) -> dict | None:
    db = get_db()
    row = db.execute(
        "SELECT id, full_name, email, institution, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return dict(row) if row else None
