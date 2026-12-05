from flask import Blueprint, g, jsonify, request
from app.database.db import log_activity
from app.models.user_model import create_user, get_user_by_email
from app.utils.security import (
    create_access_token,
    hash_password,
    revoke_token,
    token_required,
    verify_password,
)
from app.utils.validators import validate_email, validate_password

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    institution = str(data.get("institution", "")).strip()[:150]

    if not full_name:
        return jsonify({"error": "Full name is required."}), 400
    if not validate_email(email):
        return jsonify({"error": "Please provide a valid email address."}), 400
    pwd_error = validate_password(password)
    if pwd_error:
        return jsonify({"error": pwd_error}), 400

    if get_user_by_email(email):
        return jsonify({"error": "An account with this email already exists."}), 409

    user = create_user(
        full_name=full_name[:120],
        email=email,
        password_hash=hash_password(password),
        institution=institution,
    )
    token = create_access_token(user["id"], user["email"])
    log_activity(user["id"], "auth_register", "Registered CurricuForge educator account")
    return jsonify({"token": token, "user": user}), 201


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user_row = get_user_by_email(email)
    if not user_row or not verify_password(user_row["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    token = create_access_token(user_row["id"], user_row["email"])
    safe_user = {
        "id": user_row["id"],
        "full_name": user_row["full_name"],
        "email": user_row["email"],
        "institution": user_row["institution"],
        "created_at": user_row["created_at"],
    }
    log_activity(user_row["id"], "auth_login", "Signed in to CurricuForge")
    return jsonify({"token": token, "user": safe_user}), 200


@auth_bp.post("/logout")
@token_required
def logout():
    revoke_token(g.current_jti)
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.get("/me")
@token_required
def me():
    return jsonify({"user": g.current_user}), 200
