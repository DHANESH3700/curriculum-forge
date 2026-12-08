import json
from flask import Blueprint, g, jsonify, request
from app.database.db import get_db, log_activity
from app.models.curriculum_model import get_curriculum_by_id
from app.services.groq_service import GroqService, GroqServiceError
from app.utils.security import token_required

question_bank_bp = Blueprint("question_bank", __name__, url_prefix="/api/curricula")
question_template_bp = Blueprint(
    "question_templates", __name__, url_prefix="/api/question-bank/templates"
)

QUESTION_SECTIONS = {"short_questions", "long_questions", "practical_questions"}
DIFFICULTY_LEVELS = {"Beginner", "Intermediate", "Advanced"}
BLOOM_LEVELS = {"Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"}


def _find_semester(curriculum: dict, semester_number: int) -> dict | None:
    return next(
        (
            semester
            for semester in curriculum.get("semesters", [])
            if int(semester.get("semester_number", 0)) == semester_number
        ),
        None,
    )


def _latest_bank(curriculum_id: int, semester_number: int):
    row = get_db().execute(
        """
        SELECT id, semester_number, curriculum_version, pattern_json,
               question_bank_json, created_at
        FROM curriculum_question_banks
        WHERE curriculum_id = ? AND semester_number = ?
        ORDER BY id DESC LIMIT 1
        """,
        (curriculum_id, semester_number),
    ).fetchone()
    if not row:
        return None, None
    bank = json.loads(row["question_bank_json"])
    bank.update({
        "pattern": json.loads(row["pattern_json"]),
        "id": row["id"],
        "semester_number": row["semester_number"],
        "curriculum_version": row["curriculum_version"],
        "created_at": row["created_at"],
    })
    return row, bank


def _save_bank(row_id: int, bank: dict) -> None:
    db = get_db()
    db.execute(
        """
        UPDATE curriculum_question_banks
        SET pattern_json = ?, question_bank_json = ?
        WHERE id = ?
        """,
        (
            json.dumps(bank["pattern"]),
            json.dumps({
                key: bank[key]
                for key in QUESTION_SECTIONS
            }),
            row_id,
        ),
    )
    db.commit()


@question_bank_bp.get("/<int:curriculum_id>/question-bank")
@token_required
def get_question_bank(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    raw_semester = request.args.get("semester_number")
    try:
        semester_number = int(raw_semester) if raw_semester else int(
            curriculum.get("semesters", [{}])[0].get("semester_number", 1)
        )
    except (TypeError, ValueError, IndexError):
        return jsonify({"error": "A valid semester_number is required."}), 400
    semester = _find_semester(curriculum, semester_number)
    if not semester:
        return jsonify({"error": "Semester not found."}), 404

    _, bank = _latest_bank(curriculum_id, semester_number)
    if not bank:
        return jsonify({"question_bank": None}), 200
    return jsonify({"question_bank": bank}), 200


@question_bank_bp.post("/<int:curriculum_id>/question-bank")
@token_required
def generate_question_bank(curriculum_id: int):
    user_id = g.current_user["id"]
    curriculum = get_curriculum_by_id(curriculum_id, user_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    payload = request.get_json(silent=True) or {}
    try:
        semester_number = int(payload.get("semester_number", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "A valid semester_number is required."}), 400
    semester = _find_semester(curriculum, semester_number)
    if not semester:
        return jsonify({"error": "Semester not found."}), 404

    difficulty_balance = str(payload.get("difficulty_balance", "balanced")).lower()
    if difficulty_balance not in {"balanced", "beginner", "intermediate", "advanced"}:
        return jsonify({"error": "Choose a valid difficulty balance."}), 400
    bloom_focus = str(payload.get("bloom_focus", "balanced")).lower()
    if bloom_focus not in {"balanced", *{level.lower() for level in BLOOM_LEVELS}}:
        return jsonify({"error": "Choose a valid Bloom taxonomy focus."}), 400
    submitted_weights = payload.get("chapter_weights", {})
    if not isinstance(submitted_weights, dict):
        return jsonify({"error": "Chapter weights must be an object."}), 400
    chapter_weights = {}
    for module in semester.get("modules", []):
        name = module.get("title", "Chapter")
        try:
            weight = int(submitted_weights.get(name, 1))
        except (TypeError, ValueError):
            return jsonify({"error": f"Invalid chapter weight for '{name}'."}), 400
        if weight < 1 or weight > 5:
            return jsonify({"error": "Chapter weights must be between 1 and 5."}), 400
        chapter_weights[name] = weight

    try:
        bank = GroqService().generate_question_bank(
            curriculum,
            semester,
            {
                "difficulty_balance": difficulty_balance,
                "bloom_focus": bloom_focus,
                "chapter_weights": chapter_weights,
            },
        )
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code

    db = get_db()
    db.execute(
        """
        INSERT INTO curriculum_question_banks (
            curriculum_id, semester_number, curriculum_version,
            pattern_json, question_bank_json
        )
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            curriculum_id,
            semester_number,
            curriculum.get("current_version", 1),
            json.dumps(bank["pattern"]),
            json.dumps(
                {
                    "short_questions": bank["short_questions"],
                    "long_questions": bank["long_questions"],
                    "practical_questions": bank["practical_questions"],
                }
            ),
        ),
    )
    db.commit()
    row = db.execute(
        """
        SELECT id, created_at FROM curriculum_question_banks
        WHERE curriculum_id = ? AND semester_number = ?
        ORDER BY id DESC LIMIT 1
        """,
        (curriculum_id, semester_number),
    ).fetchone()
    bank.update({
        "id": row["id"],
        "semester_number": semester_number,
        "curriculum_version": curriculum.get("current_version", 1),
        "created_at": row["created_at"],
    })
    log_activity(
        user_id,
        "question_bank_generate",
        f"Generated semester question bank for '{curriculum['title']}'",
    )
    return jsonify({"question_bank": bank}), 201


@question_bank_bp.put("/<int:curriculum_id>/question-bank/questions/<section>/<int:number>")
@token_required
def update_question(curriculum_id: int, section: str, number: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    if section not in QUESTION_SECTIONS:
        return jsonify({"error": "Unknown question section."}), 400
    try:
        semester_number = int(request.args.get("semester_number", "1"))
    except ValueError:
        return jsonify({"error": "semester_number must be an integer."}), 400
    row, bank = _latest_bank(curriculum_id, semester_number)
    if not bank:
        return jsonify({"error": "Question bank not found."}), 404

    question = next(
        (item for item in bank[section] if int(item.get("number", 0)) == number),
        None,
    )
    if not question:
        return jsonify({"error": "Question not found."}), 404
    data = request.get_json(silent=True) or {}
    if "question" in data:
        text = str(data["question"]).strip()
        if not text:
            return jsonify({"error": "Question text cannot be empty."}), 400
        question["question"] = text[:4000]
    if "answer_outline" in data:
        question["answer_outline"] = str(data["answer_outline"]).strip()[:4000]
    if "chapter" in data:
        chapter = str(data["chapter"])
        if chapter not in bank["pattern"].get("chapters", []):
            return jsonify({"error": "Question chapter must match a syllabus chapter."}), 400
        question["chapter"] = chapter
    if "difficulty" in data:
        difficulty = str(data["difficulty"]).title()
        if difficulty not in DIFFICULTY_LEVELS:
            return jsonify({"error": "Invalid question difficulty."}), 400
        question["difficulty"] = difficulty
    if "bloom_level" in data:
        bloom_level = str(data["bloom_level"]).title()
        if bloom_level not in BLOOM_LEVELS:
            return jsonify({"error": "Invalid Bloom taxonomy level."}), 400
        question["bloom_level"] = bloom_level
    if "approved" in data:
        if not isinstance(data["approved"], bool):
            return jsonify({"error": "approved must be a boolean."}), 400
        question["approved"] = data["approved"]
    _save_bank(row["id"], bank)
    return jsonify({"question_bank": bank}), 200


@question_bank_bp.put("/<int:curriculum_id>/question-bank/reorder")
@token_required
def reorder_questions(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    section = str(data.get("section", ""))
    if section not in QUESTION_SECTIONS:
        return jsonify({"error": "Unknown question section."}), 400
    try:
        semester_number = int(data.get("semester_number", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "A valid semester_number is required."}), 400
    row, bank = _latest_bank(curriculum_id, semester_number)
    if not bank:
        return jsonify({"error": "Question bank not found."}), 404
    order = data.get("order")
    questions = bank[section]
    if (
        not isinstance(order, list)
        or any(type(number) is not int for number in order)
        or len(order) != len(questions)
        or set(order) != {item["number"] for item in questions}
    ):
        return jsonify({"error": "Order must include every question number exactly once."}), 400
    by_number = {item["number"]: item for item in questions}
    bank[section] = [by_number[number] for number in order]
    for index, item in enumerate(bank[section], start=1):
        item["number"] = index
    _save_bank(row["id"], bank)
    return jsonify({"question_bank": bank}), 200


@question_bank_bp.put("/<int:curriculum_id>/question-bank/review")
@token_required
def review_question_set(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    section = data.get("section")
    if section is not None and (
        not isinstance(section, str) or section not in QUESTION_SECTIONS
    ):
        return jsonify({"error": "Unknown question section."}), 400
    if not isinstance(data.get("approved"), bool):
        return jsonify({"error": "approved must be a boolean."}), 400
    try:
        semester_number = int(data.get("semester_number", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "A valid semester_number is required."}), 400
    row, bank = _latest_bank(curriculum_id, semester_number)
    if not bank:
        return jsonify({"error": "Question bank not found."}), 404
    sections = [section] if section else sorted(QUESTION_SECTIONS)
    for key in sections:
        for item in bank[key]:
            item["approved"] = data["approved"]
    _save_bank(row["id"], bank)
    return jsonify({"question_bank": bank}), 200


@question_bank_bp.post("/<int:curriculum_id>/question-bank/questions/<section>/<int:number>/regenerate")
@token_required
def regenerate_question(curriculum_id: int, section: str, number: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    if section not in QUESTION_SECTIONS:
        return jsonify({"error": "Unknown question section."}), 400
    try:
        semester_number = int(request.args.get("semester_number", "1"))
    except ValueError:
        return jsonify({"error": "semester_number must be an integer."}), 400
    semester = _find_semester(curriculum, semester_number)
    row, bank = _latest_bank(curriculum_id, semester_number)
    if not semester or not bank:
        return jsonify({"error": "Question bank or semester not found."}), 404
    question = next(
        (item for item in bank[section] if int(item.get("number", 0)) == number),
        None,
    )
    if not question:
        return jsonify({"error": "Question not found."}), 404
    try:
        replacement = GroqService().regenerate_question(
            curriculum, semester, question, section.replace("_questions", "")
        )
    except GroqServiceError as exc:
        return jsonify({"error": exc.message}), exc.status_code
    bank[section][bank[section].index(question)] = replacement
    _save_bank(row["id"], bank)
    return jsonify({"question_bank": bank}), 200


@question_bank_bp.get("/<int:curriculum_id>/question-bank/papers")
@token_required
def list_exam_papers(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    try:
        semester_number = int(request.args.get("semester_number", "1"))
    except ValueError:
        return jsonify({"error": "semester_number must be an integer."}), 400
    rows = get_db().execute(
        """
        SELECT id, title, paper_json, created_at
        FROM curriculum_exam_papers
        WHERE curriculum_id = ? AND semester_number = ?
        ORDER BY id DESC
        """,
        (curriculum_id, semester_number),
    ).fetchall()
    papers = []
    for row in rows:
        paper = json.loads(row["paper_json"])
        paper.update({"id": row["id"], "title": row["title"], "created_at": row["created_at"]})
        papers.append(paper)
    return jsonify({"papers": papers}), 200


def _balanced_selection(questions: list[dict], count: int) -> list[dict]:
    import random

    rng = random.SystemRandom()
    groups = {}
    seen_questions = set()
    for question in questions:
        question_key = " ".join(str(question.get("question", "")).lower().split())
        if not question_key or question_key in seen_questions:
            continue
        seen_questions.add(question_key)
        groups.setdefault(question.get("chapter", ""), []).append(question)
    selected = []
    for chapter in sorted(groups):
        if len(selected) == count:
            break
        selected.append(rng.choice(groups[chapter]))
    unique_questions = [item for group in groups.values() for item in group]
    remaining = [item for item in unique_questions if item not in selected]
    selected.extend(rng.sample(remaining, count - len(selected)))
    rng.shuffle(selected)
    return selected


@question_bank_bp.post("/<int:curriculum_id>/question-bank/papers")
@token_required
def create_exam_papers(curriculum_id: int):
    curriculum = get_curriculum_by_id(curriculum_id, g.current_user["id"])
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    try:
        semester_number = int(data.get("semester_number", 0))
        variants = int(data.get("variants", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid semester_number and variants are required."}), 400
    if variants < 1 or variants > 3:
        return jsonify({"error": "Create between 1 and 3 paper versions at a time."}), 400
    if not _find_semester(curriculum, semester_number):
        return jsonify({"error": "Semester not found."}), 404
    row, bank = _latest_bank(curriculum_id, semester_number)
    if not bank:
        return jsonify({"error": "Generate a question bank before building an exam paper."}), 404
    if row["curriculum_version"] != curriculum.get("current_version", 1):
        return jsonify({"error": "Curriculum changed since this question bank was generated. Regenerate the bank before building exam papers."}), 409

    short_questions = bank["short_questions"]
    long_questions = bank["long_questions"]
    manual = data.get("question_numbers")
    selections = []
    if manual is not None:
        if variants != 1 or not isinstance(manual, dict):
            return jsonify({"error": "Manual selection creates exactly one paper."}), 400
        if not isinstance(manual.get("short"), list) or not isinstance(
            manual.get("long"), list
        ):
            return jsonify({"error": "Manual short and long question lists are required."}), 400
        try:
            short_numbers = [int(value) for value in manual.get("short", [])]
            long_numbers = [int(value) for value in manual.get("long", [])]
        except (TypeError, ValueError):
            return jsonify({"error": "Question numbers must be integers."}), 400
        if len(set(short_numbers)) != 10 or len(set(long_numbers)) != 5:
            return jsonify({"error": "Select 10 unique short and 5 unique long questions."}), 400
        short_by_number = {item["number"]: item for item in short_questions}
        long_by_number = {item["number"]: item for item in long_questions}
        if not set(short_numbers).issubset(short_by_number) or not set(long_numbers).issubset(long_by_number):
            return jsonify({"error": "Selection includes an unknown question number."}), 400
        selected_short = [short_by_number[number] for number in short_numbers]
        selected_long = [long_by_number[number] for number in long_numbers]
        unique_texts = {
            " ".join(str(item.get("question", "")).lower().split())
            for item in selected_short + selected_long
        }
        if len(unique_texts) != 15:
            return jsonify({"error": "Each exam paper must contain distinct question text."}), 400
        selections.append((selected_short, selected_long))
    else:
        unique_short = len({
            " ".join(str(item.get("question", "")).lower().split())
            for item in short_questions
        })
        unique_long = len({
            " ".join(str(item.get("question", "")).lower().split())
            for item in long_questions
        })
        if unique_short < 10 or unique_long < 5:
            return jsonify({"error": "The bank does not contain enough distinct questions to build this paper."}), 400
        used_signatures = set()
        for _ in range(variants):
            for attempt in range(100):
                short = _balanced_selection(short_questions, 10)
                long = _balanced_selection(long_questions, 5)
                signature = (
                    tuple(sorted(item["number"] for item in short)),
                    tuple(sorted(item["number"] for item in long)),
                )
                question_texts = {
                    " ".join(str(item.get("question", "")).lower().split())
                    for item in short + long
                }
                if signature not in used_signatures and len(question_texts) == 15:
                    used_signatures.add(signature)
                    selections.append((short, long))
                    break
            else:
                return jsonify({"error": "Could not create distinct paper versions; try fewer versions."}), 400

    db = get_db()
    papers = []
    for index, (short, long) in enumerate(selections):
        title = str(data.get("title") or "Semester Exam").strip()[:180]
        if variants > 1:
            title = f"{title} - Version {chr(ord('A') + index)}"
        paper = {
            "title": title,
            "semester_number": semester_number,
            "total_marks": 70,
            "sections": [
                {"title": "Section A - Short Answers", "marks_each": 2, "attempt": 10, "questions": short},
                {"title": "Section B - Long Answers", "marks_each": 10, "attempt": 5, "questions": long},
            ],
        }
        cursor = db.execute(
            """
            INSERT INTO curriculum_exam_papers (
                curriculum_id, semester_number, question_bank_id, title, paper_json
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (curriculum_id, semester_number, row["id"], title, json.dumps(paper)),
        )
        paper["id"] = cursor.lastrowid
        papers.append(paper)
    db.commit()
    log_activity(
        g.current_user["id"],
        "exam_paper_create",
        f"Built {len(papers)} exam paper version(s) for '{curriculum['title']}'",
    )
    return jsonify({"papers": papers}), 201


@question_template_bp.get("")
@token_required
def list_question_templates():
    rows = get_db().execute(
        """
        SELECT id, title, settings_json, created_at, updated_at
        FROM instructor_question_templates
        WHERE user_id = ?
        ORDER BY title COLLATE NOCASE
        """,
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({
        "templates": [
            {**dict(row), "settings": json.loads(row["settings_json"])}
            for row in rows
        ]
    }), 200


@question_template_bp.post("")
@token_required
def create_question_template():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    settings = data.get("settings")
    if not title or len(title) > 120:
        return jsonify({"error": "Template title is required and must be 120 characters or fewer."}), 400
    if not isinstance(settings, dict):
        return jsonify({"error": "Template settings must be an object."}), 400
    user_id = g.current_user["id"]
    db = get_db()
    exists = db.execute(
        "SELECT id FROM instructor_question_templates WHERE user_id = ? AND title = ?",
        (user_id, title),
    ).fetchone()
    if exists:
        return jsonify({"error": "A template with this title already exists."}), 409
    cursor = db.execute(
        """
        INSERT INTO instructor_question_templates (user_id, title, settings_json)
        VALUES (?, ?, ?)
        """,
        (user_id, title, json.dumps(settings)),
    )
    db.commit()
    row = db.execute(
        "SELECT id, title, created_at FROM instructor_question_templates WHERE id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return jsonify({"template": {**dict(row), "settings": settings}}), 201


@question_template_bp.delete("/<int:template_id>")
@token_required
def delete_question_template(template_id: int):
    cursor = get_db().execute(
        "DELETE FROM instructor_question_templates WHERE id = ? AND user_id = ?",
        (template_id, g.current_user["id"]),
    )
    get_db().commit()
    if not cursor.rowcount:
        return jsonify({"error": "Template not found."}), 404
    return jsonify({"message": "Template deleted."}), 200
