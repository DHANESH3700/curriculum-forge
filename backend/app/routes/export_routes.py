import re
import json
from flask import Blueprint, g, jsonify, request, send_file
from app.database.db import get_db
from app.models.curriculum_model import get_curriculum_by_id
from app.services.export_service import (
    export_curriculum_docx,
    export_curriculum_pdf,
    export_canvas_qti_package,
    export_exam_paper_pdf,
    export_moodle_question_xml,
    export_question_bank_pdf,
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


@export_bp.get("/<int:curriculum_id>/question-bank.pdf")
@token_required
def download_question_bank_pdf(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    try:
        semester_number = int(request.args.get("semester_number", "1"))
    except ValueError:
        return jsonify({"error": "semester_number must be an integer."}), 400
    semester = next(
        (
            item
            for item in curriculum.get("semesters", [])
            if int(item.get("semester_number", 0)) == semester_number
        ),
        None,
    )
    if not semester:
        return jsonify({"error": "Semester not found."}), 404

    row = get_db().execute(
        """
        SELECT pattern_json, question_bank_json
        FROM curriculum_question_banks
        WHERE curriculum_id = ? AND semester_number = ?
        ORDER BY id DESC LIMIT 1
        """,
        (curriculum_id, semester_number),
    ).fetchone()
    if not row:
        return jsonify({"error": "Generate a question bank before downloading it."}), 404
    bank = json.loads(row["question_bank_json"])
    bank["pattern"] = json.loads(row["pattern_json"])
    pdf_stream = export_question_bank_pdf(curriculum, semester, bank)
    filename = f"{_slugify(curriculum.get('title'))}-semester-{semester_number}-question-bank.pdf"
    return send_file(
        pdf_stream,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


def _get_exam_paper(curriculum_id: int, paper_id: int):
    row = get_db().execute(
        """
        SELECT title, paper_json
        FROM curriculum_exam_papers
        WHERE id = ? AND curriculum_id = ?
        """,
        (paper_id, curriculum_id),
    ).fetchone()
    if not row:
        return None
    paper = json.loads(row["paper_json"])
    paper["title"] = row["title"]
    return paper


@export_bp.get("/<int:curriculum_id>/exam-paper.pdf")
@token_required
def download_exam_paper(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    try:
        paper_id = int(request.args.get("paper_id", "0"))
    except ValueError:
        return jsonify({"error": "paper_id must be an integer."}), 400
    paper = _get_exam_paper(curriculum_id, paper_id)
    if not paper:
        return jsonify({"error": "Exam paper not found."}), 404
    pdf_stream = export_exam_paper_pdf(curriculum, paper)
    filename = f"{_slugify(curriculum['title'])}-{_slugify(paper['title'])}.pdf"
    return send_file(
        pdf_stream,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@export_bp.get("/<int:curriculum_id>/answer-key.pdf")
@token_required
def download_answer_key(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    try:
        paper_id = int(request.args.get("paper_id", "0"))
    except ValueError:
        return jsonify({"error": "paper_id must be an integer."}), 400
    paper = _get_exam_paper(curriculum_id, paper_id)
    if not paper:
        return jsonify({"error": "Exam paper not found."}), 404
    pdf_stream = export_exam_paper_pdf(curriculum, paper, include_answers=True)
    filename = f"{_slugify(curriculum['title'])}-{_slugify(paper['title'])}-answer-key.pdf"
    return send_file(
        pdf_stream,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@export_bp.get("/<int:curriculum_id>/question-bank.moodle.xml")
@token_required
def download_moodle_question_bank(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    try:
        semester_number = int(request.args.get("semester_number", "1"))
    except ValueError:
        return jsonify({"error": "semester_number must be an integer."}), 400
    row = get_db().execute(
        """
        SELECT question_bank_json FROM curriculum_question_banks
        WHERE curriculum_id = ? AND semester_number = ?
        ORDER BY id DESC LIMIT 1
        """,
        (curriculum_id, semester_number),
    ).fetchone()
    if not row:
        return jsonify({"error": "Generate a question bank before exporting it."}), 404
    bank = json.loads(row["question_bank_json"])
    xml_stream = export_moodle_question_xml(curriculum, bank)
    filename = f"{_slugify(curriculum['title'])}-semester-{semester_number}-questions.xml"
    return send_file(
        xml_stream,
        mimetype="application/xml",
        as_attachment=True,
        download_name=filename,
    )


@export_bp.get("/<int:curriculum_id>/question-bank.qti.zip")
@token_required
def download_canvas_qti_question_bank(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    try:
        semester_number = int(request.args.get("semester_number", "1"))
    except ValueError:
        return jsonify({"error": "semester_number must be an integer."}), 400
    row = get_db().execute(
        """
        SELECT question_bank_json FROM curriculum_question_banks
        WHERE curriculum_id = ? AND semester_number = ?
        ORDER BY id DESC LIMIT 1
        """,
        (curriculum_id, semester_number),
    ).fetchone()
    if not row:
        return jsonify({"error": "Generate a question bank before exporting it."}), 404
    bank = json.loads(row["question_bank_json"])
    qti_package = export_canvas_qti_package(curriculum, bank, semester_number)
    filename = f"{_slugify(curriculum['title'])}-semester-{semester_number}-canvas-qti.zip"
    return send_file(
        qti_package,
        mimetype="application/zip",
        as_attachment=True,
        download_name=filename,
    )
