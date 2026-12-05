import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
import jwt
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from app.database.db import get_db


def hash_password(password: str) -> str:
    """Hash a plaintext password using Werkzeug's strong cryptographic hash."""
    return generate_password_hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verify a plaintext password against its stored hash."""
    return check_password_hash(password_hash, password)


def create_access_token(user_id: int, email: str) -> str:
    """Create a signed JWT token with unique jti for revocation support."""
    now = datetime.now(timezone.utc)
    exp = now + timedelta(hours=current_app.config["JWT_EXPIRATION_HOURS"])
    payload = {
        "sub": str(user_id),
        "email": email,
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    return jwt.decode(
        token,
        current_app.config["JWT_SECRET_KEY"],
        algorithms=["HS256"],
    )


def revoke_token(jti: str) -> None:
    """Store a revoked JWT identifier so logged-out tokens cannot be reused."""
    if not jti:
        return
    db = get_db()
    db.execute("INSERT OR IGNORE INTO revoked_tokens (jti) VALUES (?)", (jti,))
    db.commit()


def is_token_revoked(jti: str) -> bool:
    """Check if a JWT identifier has been revoked."""
    if not jti:
        return True
    db = get_db()
    row = db.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone()
    return row is not None


def extract_bearer_token() -> str | None:
    """Extract Bearer token from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_header.split(" ", 1)[1].strip()
    return None


def token_required(fn):
    """Protect Flask routes with JWT authentication and user lookup."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = extract_bearer_token()
        if not token:
            return jsonify({"error": "Authentication required"}), 401

        try:
            payload = decode_access_token(token)
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Session expired. Please sign in again."}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid authentication token"}), 401

        jti = payload.get("jti", "")
        if is_token_revoked(jti):
            return jsonify({"error": "Token has been revoked. Please sign in again."}), 401

        try:
            user_id = int(payload["sub"])
        except (KeyError, ValueError, TypeError):
            return jsonify({"error": "Invalid token subject"}), 401

        db = get_db()
        user = db.execute(
            "SELECT id, full_name, email, institution, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        if not user:
            return jsonify({"error": "User account not found"}), 401

        g.current_user = dict(user)
        g.current_jti = jti
        return fn(*args, **kwargs)

    return wrapper


def safe_upload_path(upload_folder: str, original_filename: str) -> tuple[str, Path]:
    """Generate a traversal-safe unique path inside upload_folder."""
    clean_name = secure_filename(original_filename)
    if not clean_name:
        clean_name = "document.txt"
    unique_name = f"{uuid.uuid4().hex}_{clean_name}"
    base = Path(upload_folder).resolve()
    target = (base / unique_name).resolve()
    if base not in target.parents:
        raise ValueError("Invalid upload path detected")
    return unique_name, target
