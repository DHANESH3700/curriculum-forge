import csv
import io
import json
import re
from datetime import datetime, timedelta
from flask import Blueprint, g, jsonify, request, Response
from app.database.db import get_db, log_activity
from app.models.curriculum_model import get_curriculum_by_id, update_curriculum
from app.utils.security import token_required

feature_bp = Blueprint("features", __name__, url_prefix="/api/features")


def _owned_curriculum(curriculum_id):
    return get_curriculum_by_id(int(curriculum_id), g.current_user["id"])


@feature_bp.get("/<int:curriculum_id>/coverage")
@token_required
def coverage_matrix(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    outcomes = [o for o in curriculum.get("learning_outcomes", []) if o.get("outcome_type") == "CLO"]
    if not outcomes:
        outcomes = curriculum.get("learning_outcomes", [])

    module_items = []
    for semester in curriculum.get("semesters", []):
        for module in semester.get("modules", []):
            text = " ".join([
                module.get("title", ""),
                module.get("description", ""),
                *[topic.get("title", "") for topic in module.get("topics", [])],
            ]).lower()
            module_items.append({
                "id": f"s{semester.get('semester_number')}-m{len(module_items)+1}",
                "name": module.get("title", "Untitled module"),
                "text": text,
            })

    assessment_items = [
        {
            "id": f"a{i+1}",
            "name": assessment.get("title", "Assessment"),
            "text": f"{assessment.get('title','')} {assessment.get('prompt','')}".lower(),
        }
        for i, assessment in enumerate(curriculum.get("assessments", []))
    ]

    rows = []
    fully_mapped = 0
    for outcome in outcomes:
        code = outcome.get("code", "CLO")
        statement = outcome.get("statement", "")
        terms = [t for t in re.findall(r"[A-Za-z]{4,}", statement.lower()) if t not in {
            "apply", "analyze", "create", "evaluate", "understand", "demonstrate", "course"
        }]
        modules = [m["name"] for m in module_items if any(term in m["text"] for term in terms)]
        assessments = [a["name"] for a in assessment_items if any(term in a["text"] for term in terms)]
        if not terms:
            modules = [m["name"] for m in module_items[:1]]
        mapped = bool(modules or assessments)
        if modules and assessments:
            fully_mapped += 1
        rows.append({
            "code": code,
            "statement": statement,
            "bloom_level": outcome.get("bloom_level", ""),
            "category": outcome.get("category", ""),
            "modules": modules,
            "assessments": assessments,
            "mapped": mapped,
        })

    score = round((fully_mapped / len(rows) * 100) if rows else 0)
    return jsonify({
        "score": score,
        "outcome_count": len(rows),
        "fully_mapped": fully_mapped,
        "rows": rows,
        "modules": [{"id": m["id"], "name": m["name"]} for m in module_items],
        "assessments": [{"id": a["id"], "name": a["name"]} for a in assessment_items],
    })


FRAMEWORKS = {
    "ABET": [
        "Student outcomes are measurable and assessable",
        "Course objectives align with program outcomes",
        "Assessment strategy uses direct evidence",
        "Curriculum includes engineering and professional context",
    ],
    "NAAC": [
        "Program outcomes and course outcomes are defined",
        "Teaching-learning methods support outcome attainment",
        "Evaluation strategy includes continuous assessment",
        "Curriculum includes experiential and project-based learning",
    ],
    "QAA": [
        "Learning outcomes use clear action verbs",
        "Assessment is aligned to learning outcomes",
        "Curriculum shows coherent progression",
        "Resources and teaching methods support delivery",
    ],
    "CUSTOM": [
        "Institutional learning outcomes are explicit",
        "Learning activities support declared outcomes",
        "Assessment evidence is documented",
        "Curriculum is reviewed and approved",
    ],
}


@feature_bp.post("/<int:curriculum_id>/accreditation")
@token_required
def accreditation_report(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    framework = str(data.get("framework", "ABET")).upper()
    if framework not in FRAMEWORKS:
        framework = "CUSTOM"

    outcomes = curriculum.get("learning_outcomes", [])
    assessments = curriculum.get("assessments", [])
    modules = sum(len(s.get("modules", [])) for s in curriculum.get("semesters", []))
    evidence = [
        bool(outcomes),
        bool(modules and outcomes),
        bool(assessments),
        bool(curriculum.get("project_recommendations") or assessments),
    ]
    items = []
    score = 0
    for criterion, met in zip(FRAMEWORKS[framework], evidence):
        status = "met" if met else "gap"
        if met:
            score += 25
        items.append({
            "criterion": criterion,
            "status": status,
            "is_ai_generated": False,
            "note": "Supported by the generated curriculum structure." if met else "Additional evidence or faculty review is required.",
        })

    report = {
        "framework": framework,
        "score": score,
        "items": items,
        "review_required": True,
        "disclaimer": "Advisory report only. Verify against the official framework and institutional policy.",
    }
    db = get_db()
    db.execute(
        "INSERT INTO curriculum_accreditation_reports (curriculum_id, framework, report_json) VALUES (?, ?, ?)",
        (curriculum_id, framework, json.dumps(report)),
    )
    db.commit()
    log_activity(g.current_user["id"], "accreditation_report", f"Generated {framework} accreditation report")
    return jsonify({"report": report}), 200


@feature_bp.get("/<int:curriculum_id>/quality")
@token_required
def quality_checks(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    findings = []
    outcomes = curriculum.get("learning_outcomes", [])
    assessments = curriculum.get("assessments", [])
    semesters = curriculum.get("semesters", [])
    modules = [m for s in semesters for m in s.get("modules", [])]
    topics = [t for m in modules for t in m.get("topics", [])]

    if len(outcomes) < 5:
        findings.append({"severity": "warning", "code": "OUTCOMES", "message": "Add at least five measurable course outcomes."})
    if not assessments:
        findings.append({"severity": "critical", "code": "ASSESSMENTS", "message": "No assessments are defined."})
    if not topics:
        findings.append({"severity": "critical", "code": "TOPICS", "message": "No instructional topics are defined."})

    planned = sum(int(t.get("teaching_hours", 0) or 0) for t in topics)
    target = int(curriculum.get("weekly_teaching_hours", 0) or 0) * int(curriculum.get("num_semesters", 1) or 1) * int(curriculum.get("course_duration", 16) if isinstance(curriculum.get("course_duration"), int) else 16)
    if target and abs(planned - target) > max(target * 0.15, 8):
        findings.append({"severity": "warning", "code": "HOURS", "message": f"Planned topic hours ({planned}) differ significantly from expected hours ({target})."})

    duplicate_titles = []
    seen = set()
    for topic in topics:
        title = topic.get("title", "").strip().lower()
        if title and title in seen:
            duplicate_titles.append(topic.get("title"))
        seen.add(title)
    if duplicate_titles:
        findings.append({"severity": "warning", "code": "DUPLICATES", "message": f"Duplicate topics found: {', '.join(set(duplicate_titles))}"})

    blooms = {str(o.get("bloom_level", "")).lower() for o in outcomes}
    if len(blooms) < 3:
        findings.append({"severity": "info", "code": "BLOOM", "message": "Use a broader range of Bloom taxonomy levels."})

    score = max(0, 100 - sum({"critical": 25, "warning": 12, "info": 5}[f["severity"]] for f in findings))
    return jsonify({"score": score, "findings": findings})


@feature_bp.get("/<int:curriculum_id>/reviews")
@token_required
def list_reviews(curriculum_id):
    if not _owned_curriculum(curriculum_id):
        return jsonify({"error": "Curriculum not found."}), 404
    rows = get_db().execute(
        "SELECT * FROM curriculum_reviews WHERE curriculum_id = ? ORDER BY id DESC",
        (curriculum_id,),
    ).fetchall()
    return jsonify({"reviews": [dict(r) for r in rows]})


@feature_bp.post("/<int:curriculum_id>/reviews")
@token_required
def create_review(curriculum_id):
    if not _owned_curriculum(curriculum_id):
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    reviewer_name = str(data.get("reviewer_name", "")).strip()
    reviewer_email = str(data.get("reviewer_email", "")).strip()
    if not reviewer_name or not reviewer_email:
        return jsonify({"error": "Reviewer name and email are required."}), 400
    status = str(data.get("status", "pending"))
    if status not in {"pending", "in_review", "approved", "changes_requested"}:
        status = "pending"
    db = get_db()
    cur = db.execute(
        "INSERT INTO curriculum_reviews (curriculum_id, reviewer_name, reviewer_email, status, comment, section) VALUES (?, ?, ?, ?, ?, ?)",
        (curriculum_id, reviewer_name[:200], reviewer_email[:254], status, str(data.get("comment", ""))[:4000], str(data.get("section", "General"))[:120]),
    )
    db.commit()
    row = db.execute("SELECT * FROM curriculum_reviews WHERE id = ?", (cur.lastrowid,)).fetchone()
    log_activity(g.current_user["id"], "curriculum_review", f"Added review request for {reviewer_name}")
    return jsonify({"review": dict(row)}), 201


@feature_bp.put("/<int:curriculum_id>/reviews/<int:review_id>")
@token_required
def update_review(curriculum_id, review_id):
    if not _owned_curriculum(curriculum_id):
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "pending"))
    if status not in {"pending", "in_review", "approved", "changes_requested"}:
        status = "pending"
    db = get_db()
    cur = db.execute(
        "UPDATE curriculum_reviews SET status = ?, comment = ?, section = ?, updated_at = datetime('now') WHERE id = ? AND curriculum_id = ?",
        (status, str(data.get("comment", ""))[:4000], str(data.get("section", "General"))[:120], review_id, curriculum_id),
    )
    db.commit()
    if not cur.rowcount:
        return jsonify({"error": "Review not found."}), 404
    row = db.execute("SELECT * FROM curriculum_reviews WHERE id = ?", (review_id,)).fetchone()
    return jsonify({"review": dict(row)})


@feature_bp.post("/<int:curriculum_id>/proposal")
@token_required
def generate_applyable_proposal(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    intent = str(data.get("intent", "workload")).strip().lower()

    if intent == "assessment":
        patch = {
            "assessments": (curriculum.get("assessments", []) or []) + [{
                "assessment_type": "Project",
                "difficulty": "Advanced",
                "title": "Integrated Real-World Capstone",
                "prompt": "Apply course concepts to solve a faculty-approved real-world problem.",
                "options": [],
                "answer_key": "Faculty rubric-based evaluation",
                "rubric": "Problem analysis 25%; implementation 35%; evidence 20%; communication 20%",
            }]
        }
        title = "Add an integrated capstone assessment"
        description = "Adds a project-based assessment that evaluates practical application and communication."
    elif intent == "outcomes":
        patch = {
            "learning_outcomes": curriculum.get("learning_outcomes", []) + [{
                "code": f"CLO-{len(curriculum.get('learning_outcomes', [])) + 1}",
                "outcome_type": "CLO",
                "bloom_level": "Create",
                "category": "Application-based",
                "statement": "Design and evaluate an original solution that integrates the major concepts of the course.",
            }]
        }
        title = "Add a higher-order learning outcome"
        description = "Adds a measurable Create-level outcome with explicit application and evaluation."
    else:
        topics = []
        changed = False
        for semester in curriculum.get("semesters", []):
            next_semester = dict(semester)
            next_modules = []
            for module in semester.get("modules", []):
                next_module = dict(module)
                next_topics = []
                for topic in module.get("topics", []):
                    next_topic = dict(topic)
                    hours = int(next_topic.get("teaching_hours", 2) or 2)
                    if hours > 2:
                        next_topic["teaching_hours"] = max(2, hours - 1)
                        changed = True
                    next_topics.append(next_topic)
                next_module["topics"] = next_topics
                next_modules.append(next_module)
            next_semester["modules"] = next_modules
            topics.append(next_semester)
        patch = {"semesters": topics}
        title = "Balance weekly workload"
        description = "Reduces oversized topic allocations by one hour while preserving minimum instructional time."
        if not changed:
            description = "The planned topic allocations are already within the baseline workload."

    before = json.dumps(patch, sort_keys=True)[:1200]
    return jsonify({
        "proposal": {
            "title": title,
            "description": description,
            "intent": intent,
            "before": before,
            "after": "Approved change will be written to the curriculum and saved as a new version.",
            "patch": patch,
        }
    })


@feature_bp.post("/<int:curriculum_id>/proposal/apply")
@token_required
def apply_proposal(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404
    data = request.get_json(silent=True) or {}
    patch = data.get("patch")
    if not isinstance(patch, dict):
        return jsonify({"error": "A valid proposal patch is required."}), 400
    allowed = {"learning_outcomes", "assessments", "semesters"}
    safe_patch = {key: value for key, value in patch.items() if key in allowed}
    if not safe_patch:
        return jsonify({"error": "Proposal contains no editable curriculum sections."}), 400

    payload = dict(curriculum)
    payload.update(safe_patch)
    payload["create_version"] = True
    payload["version_note"] = str(data.get("title", "Applied AI proposal"))
    updated = update_curriculum(curriculum_id, g.current_user["id"], payload)
    log_activity(g.current_user["id"], "ai_proposal_apply", f"Applied AI proposal to '{curriculum['title']}'")
    return jsonify({"curriculum": updated})


@feature_bp.get("/<int:curriculum_id>/export/calendar")
@token_required
def export_calendar(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//CurricuForge//Curriculum Calendar//EN"]
    for semester in curriculum.get("semesters", []):
        schedule = semester.get("schedule", {})
        for session in schedule.get("sessions", []):
            date = str(session.get("date", ""))
            start = str(session.get("start_time", "09:00"))
            end = str(session.get("end_time", "10:00"))
            try:
                start_dt = datetime.strptime(f"{date} {start}", "%Y-%m-%d %H:%M")
                end_dt = datetime.strptime(f"{date} {end}", "%Y-%m-%d %H:%M")
            except ValueError:
                continue
            topic_names = []
            for topic in session.get("topics", [])[:3]:
                if isinstance(topic, dict):
                    topic_names.append(str(topic.get("title", topic.get("unit_name", "Topic"))))
                else:
                    topic_names.append(str(topic))
            summary = f"Semester {semester.get('semester_number', 1)} - " + ", ".join(topic_names)
            escaped_summary = summary[:200].replace(",", r"\,").replace("\n", " ")
            lines += [
                "BEGIN:VEVENT",
                f"UID:{curriculum_id}-{semester.get('semester_number')}-{session.get('session_number')}@curricuforge",
                f"DTSTART:{start_dt.strftime('%Y%m%dT%H%M%S')}",
                f"DTEND:{end_dt.strftime('%Y%m%dT%H%M%S')}",
                f"SUMMARY:{escaped_summary}",
                "END:VEVENT",
            ]
    lines.append("END:VCALENDAR")
    body = "\r\n".join(lines) + "\r\n"
    slug = re.sub(r"[^a-z0-9]+", "-", curriculum["title"].lower()).strip("-") or "curriculum"
    return Response(body, mimetype="text/calendar", headers={"Content-Disposition": f"attachment; filename={slug}.ics"})


@feature_bp.get("/<int:curriculum_id>/export/canvas")
@token_required
def export_canvas_csv(curriculum_id):
    curriculum = _owned_curriculum(curriculum_id)
    if not curriculum:
        return jsonify({"error": "Curriculum not found."}), 404

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Module", "Topic", "Description", "Teaching Hours", "Practical Activities"])
    for semester in curriculum.get("semesters", []):
        for module in semester.get("modules", []):
            for topic in module.get("topics", []):
                writer.writerow([
                    f"Semester {semester.get('semester_number')} - {module.get('title')}",
                    topic.get("title"),
                    topic.get("unit_name", ""),
                    topic.get("teaching_hours", ""),
                    "; ".join(topic.get("practical_activities", []) or []),
                ])
    slug = re.sub(r"[^a-z0-9]+", "-", curriculum["title"].lower()).strip("-") or "curriculum"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={slug}-canvas.csv"},
    )
