from flask import Blueprint, g, jsonify
from app.database.db import get_db
from app.utils.security import token_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/stats")
@token_required
def get_dashboard_stats():
    user_id = g.current_user["id"]
    db = get_db()

    counts = db.execute(
        """
        SELECT
            COUNT(*) AS total_curricula,
            SUM(CASE WHEN status = 'published' THEN 1 ELSE 0 END) AS published_curricula,
            SUM(CASE WHEN status = 'draft' THEN 1 ELSE 0 END) AS draft_curricula
        FROM curricula
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()

    ai_gens = db.execute(
        """
        SELECT COUNT(*) AS total
        FROM activity_logs
        WHERE user_id = ? AND action_type IN (
            'curriculum_generate', 'ai_outcomes', 'ai_assessments', 'ai_industry'
        )
        """,
        (user_id,),
    ).fetchone()

    doc_count = db.execute(
        "SELECT COUNT(*) AS total FROM uploaded_documents WHERE user_id = ?",
        (user_id,),
    ).fetchone()

    recent_curricula = db.execute(
        """
        SELECT c.id, c.title, c.discipline, c.educational_level, c.status,
               c.current_version, c.created_at, c.updated_at,
               co.num_semesters, co.total_credits
        FROM curricula c
        LEFT JOIN courses co ON co.curriculum_id = c.id
        WHERE c.user_id = ?
        ORDER BY c.updated_at DESC, c.id DESC
        LIMIT 5
        """,
        (user_id,),
    ).fetchall()

    recent_activities = db.execute(
        """
        SELECT id, action_type, description, created_at AS timestamp
        FROM activity_logs
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 8
        """,
        (user_id,),
    ).fetchall()

    return jsonify(
        {
            "stats": {
                "total_curricula": counts["total_curricula"] or 0,
                "published_curricula": counts["published_curricula"] or 0,
                "draft_curricula": counts["draft_curricula"] or 0,
                "total_ai_generations": ai_gens["total"] or 0,
                "total_documents": doc_count["total"] or 0,
            },
            "recent_curricula": [dict(r) for r in recent_curricula],
            "recent_activities": [dict(r) for r in recent_activities],
        }
    ), 200
