import re
from flask import Blueprint, g, jsonify, send_file
from app.models.curriculum_model import get_curriculum_by_id
from app.services.export_service import (
    export_curriculum_docx,
    export_curriculum_pdf,
)
from app.utils.security import token_required

export_bp = Blueprint("export", __name__, url_prefix="/api/export")


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "curriculum").lower()).strip("-")
    return slug or "curriculum"


@export_bp.get("/<int:curriculum_id>/pdf")
@token_required
def download_pdf(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    pdf_stream = export_curriculum_pdf(curriculum)
    filename = f"{_slugify(curriculum.get('title'))}.pdf"
    return send_file(
        pdf_stream,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@export_bp.get("/<int:curriculum_id>/docx")
@token_required
def download_docx(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    docx_stream = export_curriculum_docx(curriculum)
    filename = f"{_slugify(curriculum.get('title'))}.docx"
    return send_file(
        docx_stream,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        as_attachment=True,
        download_name=filename,
    )
