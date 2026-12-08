from flask import Blueprint, current_app, g, jsonify, request
from app.database.db import log_activity
from app.models.curriculum_model import (
    create_curriculum,
    delete_curriculum,
    duplicate_curriculum,
    get_curriculum_by_id,
    list_curricula,
    restore_curriculum_version,
    update_curriculum,
)
from app.services.curriculum_normalizer import normalize_generated_curriculum
from app.services.course_catalog import (
    ACADEMIC_DISCIPLINES,
    CATALOG_CHECKED_AT,
    CATALOG_INSTITUTION,
    CATALOG_SOURCE_URL,
)
from app.services.groq_service import GroqService, GroqServiceError
from app.services.rag_service import VectorStoreService
from app.services.schedule_service import (
    ScheduleConfigError,
    generate_semester_schedules,
    validate_holiday_region,
)
from app.utils.security import token_required
from app.utils.validators import validate_curriculum_input

curricula_bp = Blueprint("curricula", __name__, url_prefix="/api/curricula")


@curricula_bp.get("/catalog")
@token_required
def get_course_catalog():
    return jsonify(
        {
            "institution": CATALOG_INSTITUTION,
            "source_url": CATALOG_SOURCE_URL,
            "checked_at": CATALOG_CHECKED_AT,
            "disciplines": ACADEMIC_DISCIPLINES,
        }
    ), 200


@curricula_bp.post("/generate")
@token_required
def generate():
    user_id = g.current_user["id"]
    payload = request.get_json(silent=True) or {}
    cleaned, err = validate_curriculum_input(payload)
    if err:
        return jsonify({"error": err}), 400

    try:
        validate_holiday_region(cleaned["holiday_region"])
    except ScheduleConfigError as exc:
        return jsonify({"error": str(exc)}), 400

    schedule_settings = {
        "semester_duration_weeks": cleaned["semester_duration_weeks"],
        "semester_start_date": cleaned["semester_start_date"],
        "weekly_teaching_hours": cleaned["weekly_teaching_hours"],
        "sessions_per_week": cleaned["sessions_per_week"],
        "class_days": cleaned["class_days"],
        "class_start_time": cleaned["class_start_time"],
        "holiday_region": cleaned["holiday_region"],
    }
    cleaned["schedule_settings"] = schedule_settings

    rag_references = []
    rag_context_text = ""
    if cleaned["use_rag"]:
        rag_query = (
            f"{cleaned['course_name']} {cleaned['academic_discipline']} "
            f"{cleaned['required_technical_skills']} {cleaned['industry_domain']}"
        ).strip()
        try:
            vs = VectorStoreService()
            rag_references = vs.retrieve_context(
                user_id=user_id,
                query=rag_query,
                engine=cleaned["rag_engine"],
                top_k=current_app.config.get("RAG_TOP_K", 5),
            )
            if rag_references:
                rag_context_text = "\n\n".join(
                    f"[Source: {r.get('title') or r.get('filename')} via {r.get('source_engine')}]\n{r['text']}"
                    for r in rag_references
                )
        except Exception:
            # RAG retrieval must not block curriculum generation if no vectors exist yet
            rag_references = []

    groq = GroqService()
    try:
        raw_curriculum = groq.generate_curriculum(cleaned, rag_context=rag_context_text)
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    normalized = normalize_generated_curriculum(raw_curriculum, cleaned)
    normalized["semesters"] = generate_semester_schedules(
        normalized["semesters"], schedule_settings
    )
    model_used = current_app.config.get("GROQ_PRIMARY_MODEL", "openai/gpt-oss-120b")
    saved = create_curriculum(
        user_id=user_id,
        req=cleaned,
        normalized=normalized,
        model_used=model_used,
        rag_references=rag_references,
    )
    log_activity(
        user_id,
        "curriculum_generate",
        f"Generated curriculum '{saved['title']}' using {model_used}",
    )
    return jsonify(
        {
            "curriculum": saved,
            "rag_references": rag_references,
            "generation_meta": {"model": model_used, "rag_chunks_used": len(rag_references)},
        }
    ), 201


@curricula_bp.get("")
@token_required
def get_all():
    user_id = g.current_user["id"]
    search = request.args.get("search", "").strip()
    discipline = request.args.get("discipline", "").strip()
    status = request.args.get("status", "").strip()
    items = list_curricula(user_id, search=search, discipline=discipline, status=status)
    return jsonify({"curricula": items, "total": len(items)}), 200


@curricula_bp.get("/<int:curriculum_id>")
@token_required
def get_one(curriculum_id: int):
    item = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not item:
        return jsonify({"error": "Curriculum not found."}), 404
    return jsonify({"curriculum": item}), 200


@curricula_bp.put("/<int:curriculum_id>")
@token_required
def update_one(curriculum_id: int):
    payload = request.get_json(silent=True) or {}
    updated = update_curriculum(curriculum_id, g.current_user["id"], payload)
    if not updated:
        return jsonify({"error": "Curriculum not found."}), 404
    log_activity(
        g.current_user["id"],
        "curriculum_update",
        f"Updated curriculum '{updated['title']}' (v{updated['current_version']})",
    )
    return jsonify({"curriculum": updated}), 200


@curricula_bp.delete("/<int:curriculum_id>")
@token_required
def delete_one(curriculum_id: int):
    deleted = delete_curriculum(curriculum_id, g.current_user["id"])
    if not deleted:
        return jsonify({"error": "Curriculum not found."}), 404
    log_activity(
        g.current_user["id"],
        "curriculum_delete",
        f"Deleted curriculum #{curriculum_id}",
    )
    return jsonify({"message": "Curriculum deleted successfully."}), 200


@curricula_bp.post("/<int:curriculum_id>/duplicate")
@token_required
def duplicate_one(curriculum_id: int):
    copy = duplicate_curriculum(curriculum_id, g.current_user["id"])
    if not copy:
        return jsonify({"error": "Curriculum not found."}), 404
    log_activity(
        g.current_user["id"],
        "curriculum_duplicate",
        f"Duplicated curriculum '{copy['title']}'",
    )
    return jsonify({"curriculum": copy}), 201


@curricula_bp.get("/<int:curriculum_id>/versions")
@token_required
def get_versions(curriculum_id: int):
    item = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not item:
        return jsonify({"error": "Curriculum not found."}), 404
    return jsonify({"versions": item.get("versions", [])}), 200


@curricula_bp.post("/<int:curriculum_id>/versions/<int:version_id>/restore")
@token_required
def restore_version(curriculum_id: int, version_id: int):
    restored = restore_curriculum_version(
        curriculum_id, version_id, g.current_user["id"]
    )
    if not restored:
        return jsonify({"error": "Curriculum or version not found."}), 404
    log_activity(
        g.current_user["id"],
        "curriculum_restore",
        f"Restored '{restored['title']}' to v{restored['current_version']}",
    )
    return jsonify({"curriculum": restored}), 200
