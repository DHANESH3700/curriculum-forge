import json
from flask import Blueprint, g, jsonify, request
from app.database.db import get_db, log_activity
from app.models.curriculum_model import get_curriculum_by_id, update_curriculum
from app.services.groq_service import GroqService, GroqServiceError
from app.utils.security import token_required

ai_bp = Blueprint("ai", __name__, url_prefix="/api/ai")


def _summarize_curriculum_for_chat(curriculum: dict | None) -> str:
    if not curriculum:
        return ""
    compact = {
        "title": curriculum.get("title"),
        "discipline": curriculum.get("discipline"),
        "level": curriculum.get("educational_level"),
        "credits": curriculum.get("total_credits"),
        "weekly_hours": curriculum.get("weekly_teaching_hours"),
        "description": curriculum.get("description"),
        "semesters": [
            {
                "semester": s.get("semester_number"),
                "title": s.get("title"),
                "modules": [m.get("title") for m in s.get("modules", [])],
            }
            for s in curriculum.get("semesters", [])
        ],
        "learning_outcomes": curriculum.get("learning_outcomes", [])[:8],
    }
    return json.dumps(compact)


@ai_bp.post("/generate-outcomes")
@token_required
def generate_outcomes():
    user_id = g.current_user["id"]
    data = request.get_json(silent=True) or {}
    curriculum_id = data.get("curriculum_id")
    if not curriculum_id:
        return jsonify({"error": "curriculum_id is required."}), 400

    curriculum = get_curriculum_by_id(int(curriculum_id), user_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    groq = GroqService()
    try:
        outcomes = groq.generate_outcomes(curriculum, focus=str(data.get("focus", "")))
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    updated = update_curriculum(
        curriculum["id"],
        user_id,
        {"learning_outcomes": outcomes},
    )
    log_activity(
        user_id, "ai_outcomes", f"Regenerated learning outcomes for '{curriculum['title']}'"
    )
    return jsonify({"learning_outcomes": updated["learning_outcomes"], "curriculum": updated}), 200


@ai_bp.post("/generate-assessments")
@token_required
def generate_assessments():
    user_id = g.current_user["id"]
    data = request.get_json(silent=True) or {}
    curriculum_id = data.get("curriculum_id")
    if not curriculum_id:
        return jsonify({"error": "curriculum_id is required."}), 400

    curriculum = get_curriculum_by_id(int(curriculum_id), user_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    difficulty = str(data.get("difficulty") or curriculum.get("difficulty") or "Intermediate")
    assessment_type = str(data.get("assessment_type") or "Mixed")

    groq = GroqService()
    try:
        assessments = groq.generate_assessments(curriculum, difficulty, assessment_type)
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    updated = update_curriculum(
        curriculum["id"],
        user_id,
        {"assessments": assessments},
    )
    log_activity(
        user_id, "ai_assessments", f"Generated {difficulty} assessments for '{curriculum['title']}'"
    )
    return jsonify({"assessments": updated["assessments"], "curriculum": updated}), 200


@ai_bp.post("/industry-alignment")
@token_required
def industry_alignment():
    user_id = g.current_user["id"]
    data = request.get_json(silent=True) or {}
    curriculum_id = data.get("curriculum_id")
    if not curriculum_id:
        return jsonify({"error": "curriculum_id is required."}), 400

    curriculum = get_curriculum_by_id(int(curriculum_id), user_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    groq = GroqService()
    try:
        alignment = groq.generate_industry_alignment(
            curriculum, target_industry=str(data.get("target_industry", ""))
        )
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    alignment["is_ai_generated"] = True
    updated = update_curriculum(
        curriculum["id"],
        user_id,
        {"industry_alignment": alignment},
    )
    log_activity(
        user_id, "ai_industry", f"Updated industry alignment for '{curriculum['title']}'"
    )
    return jsonify(
        {"industry_alignment": updated["industry_alignment"], "curriculum": updated}
    ), 200


@ai_bp.post("/chat")
@token_required
def chat():
    user_id = g.current_user["id"]
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    session_id = data.get("session_id")
    curriculum_id = data.get("curriculum_id")
    compare_id = data.get("compare_curriculum_id")

    db = get_db()
    groq = GroqService()

    if session_id:
        sess = db.execute(
            "SELECT * FROM chat_sessions WHERE id = ? AND user_id = ?",
            (int(session_id), user_id),
        ).fetchone()
        if not sess:
            return jsonify({"error": "Chat session not found."}), 404
        session_id = sess["id"]
    else:
        title = groq.summarize_session_title(message)
        cur = db.execute(
            """
            INSERT INTO chat_sessions (user_id, curriculum_id, title)
            VALUES (?, ?, ?)
            """,
            (user_id, int(curriculum_id) if curriculum_id else None, title),
        )
        db.commit()
        session_id = cur.lastrowid

    history_rows = db.execute(
        "SELECT role, content FROM chat_messages WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()
    history = [dict(r) for r in history_rows]

    primary_ctx = ""
    if curriculum_id:
        primary_curr = get_curriculum_by_id(int(curriculum_id), user_id)
        primary_ctx = _summarize_curriculum_for_chat(primary_curr)

    compare_ctx = ""
    if compare_id:
        compare_curr = get_curriculum_by_id(int(compare_id), user_id)
        compare_ctx = _summarize_curriculum_for_chat(compare_curr)

    try:
        reply = groq.chat_with_assistant(
            history=history,
            user_message=message,
            primary_context=primary_ctx,
            compare_context=compare_ctx,
        )
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    db.execute(
        "INSERT INTO chat_messages (session_id, role, content) VALUES (?, 'user', ?)",
        (session_id, message),
    )
    db.execute(
        "INSERT INTO chat_messages (session_id, role, content) VALUES (?, 'assistant', ?)",
        (session_id, reply),
    )
    db.execute(
        "UPDATE chat_sessions SET updated_at = datetime('now') WHERE id = ?",
        (session_id,),
    )
    db.commit()

    all_msgs = db.execute(
        "SELECT id, role, content, created_at FROM chat_messages WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()

    return jsonify(
        {
            "session_id": session_id,
            "reply": reply,
            "messages": [dict(m) for m in all_msgs],
        }
    ), 200


@ai_bp.get("/chat/sessions")
@token_required
def list_sessions():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, curriculum_id, title, created_at, updated_at
        FROM chat_sessions
        WHERE user_id = ?
        ORDER BY updated_at DESC, id DESC
        """,
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({"sessions": [dict(r) for r in rows]}), 200


@ai_bp.get("/chat/sessions/<int:session_id>")
@token_required
def get_session(session_id: int):
    db = get_db()
    sess = db.execute(
        "SELECT * FROM chat_sessions WHERE id = ? AND user_id = ?",
        (session_id, g.current_user["id"]),
    ).fetchone()
    if not sess:
        return jsonify({"error": "Chat session not found."}), 404
    msgs = db.execute(
        "SELECT id, role, content, created_at FROM chat_messages WHERE session_id = ? ORDER BY id",
        (session_id,),
    ).fetchall()
    return jsonify({"session": dict(sess), "messages": [dict(m) for m in msgs]}), 200


@ai_bp.delete("/chat/sessions/<int:session_id>")
@token_required
def delete_session(session_id: int):
    db = get_db()
    cur = db.execute(
        "DELETE FROM chat_sessions WHERE id = ? AND user_id = ?",
        (session_id, g.current_user["id"]),
    )
    db.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Chat session not found."}), 404
    return jsonify({"message": "Chat session deleted."}), 200
