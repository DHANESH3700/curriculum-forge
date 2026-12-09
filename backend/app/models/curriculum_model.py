import json
from app.database.db import get_db


def _loads(raw: str | None, default):
    if not raw:
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def _insert_structure_children(
    db, curriculum_id: int, normalized: dict
) -> None:
    """Insert semesters, modules, topics, outcomes, assessments, and industry alignment."""
    for sem in normalized.get("semesters", []):
        sem_cur = db.execute(
            """
            INSERT INTO semesters (
                curriculum_id, semester_number, title, summary, total_hours, schedule_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                curriculum_id,
                int(sem.get("semester_number", 1)),
                sem.get("title", "Semester"),
                sem.get("summary", ""),
                int(sem.get("total_hours", 0)),
                json.dumps(sem.get("schedule", {})),
            ),
        )
        semester_id = sem_cur.lastrowid
        for m_idx, mod in enumerate(sem.get("modules", []), start=1):
            mod_cur = db.execute(
                """
                INSERT INTO modules (semester_id, module_order, title, description, suggested_hours)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    semester_id,
                    int(mod.get("module_order", m_idx)),
                    mod.get("title", f"Module {m_idx}"),
                    mod.get("description", ""),
                    int(mod.get("suggested_hours", 0)),
                ),
            )
            module_id = mod_cur.lastrowid
            for t_idx, top in enumerate(mod.get("topics", []), start=1):
                db.execute(
                    """
                    INSERT INTO topics (
                        module_id, topic_order, unit_name, title,
                        subtopics_json, teaching_hours,
                        practical_activities_json, learning_resources_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        module_id,
                        int(top.get("topic_order", t_idx)),
                        top.get("unit_name", ""),
                        top.get("title", f"Topic {t_idx}"),
                        json.dumps(top.get("subtopics", [])),
                        int(top.get("teaching_hours", 2)),
                        json.dumps(top.get("practical_activities", [])),
                        json.dumps(top.get("learning_resources", [])),
                    ),
                )

    for lo in normalized.get("learning_outcomes", []):
        db.execute(
            """
            INSERT INTO learning_outcomes (
                curriculum_id, code, outcome_type, bloom_level, category, statement
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                curriculum_id,
                lo.get("code", "CLO-1"),
                lo.get("outcome_type", "CLO"),
                lo.get("bloom_level", "Apply"),
                lo.get("category", "Application-based"),
                lo.get("statement", ""),
            ),
        )

    for item in normalized.get("assessments", []):
        rubric_val = item.get("rubric", "")
        rubric_json = (
            json.dumps(rubric_val)
            if isinstance(rubric_val, (dict, list))
            else json.dumps(str(rubric_val))
        )
        db.execute(
            """
            INSERT INTO assessments (
                curriculum_id, assessment_type, difficulty, title,
                prompt, options_json, answer_key, rubric_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                curriculum_id,
                item.get("assessment_type", "Assignment"),
                item.get("difficulty", "Intermediate"),
                item.get("title", "Assessment"),
                item.get("prompt", ""),
                json.dumps(item.get("options", [])),
                item.get("answer_key", ""),
                rubric_json,
            ),
        )

    ind = normalized.get("industry_alignment") or {}
    db.execute(
        """
        INSERT INTO industry_skills (
            curriculum_id, technical_skills_json, emerging_technologies_json,
            industry_applications_json, recommended_tools_json,
            career_opportunities_json, skill_gap_analysis,
            suggested_improvements_json, is_ai_generated
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            curriculum_id,
            json.dumps(ind.get("technical_skills", [])),
            json.dumps(ind.get("emerging_technologies", [])),
            json.dumps(ind.get("industry_applications", [])),
            json.dumps(ind.get("recommended_tools", [])),
            json.dumps(ind.get("career_opportunities", [])),
            ind.get("skill_gap_analysis", ""),
            json.dumps(ind.get("suggested_improvements", [])),
            1 if ind.get("is_ai_generated", True) else 0,
        ),
    )


def create_curriculum(
    user_id: int,
    req: dict,
    normalized: dict,
    model_used: str,
    rag_references: list[dict] | None = None,
) -> dict:
    db = get_db()
    cur = db.execute(
        """
        INSERT INTO curricula (
            user_id, title, discipline, educational_level, degree_program,
            status, current_version, ai_model_used
        )
        VALUES (?, ?, ?, ?, ?, 'draft', 1, ?)
        """,
        (
            user_id,
            req["course_name"],
            req["academic_discipline"],
            req["educational_level"],
            req.get("degree_program", ""),
            model_used,
        ),
    )
    curriculum_id = cur.lastrowid

    db.execute(
        """
        INSERT INTO courses (
            curriculum_id, course_name, description, objectives_json, duration,
            num_semesters, weekly_teaching_hours, total_credits, prerequisites,
            difficulty, target_audience, industry_domain,
            required_technical_skills, learning_methodology,
            additional_instructions, evaluation_strategy, project_recommendations_json,
            schedule_settings_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            curriculum_id,
            req["course_name"],
            normalized.get("course_overview", ""),
            json.dumps(normalized.get("course_objectives", [])),
            req.get("course_duration", ""),
            req.get("num_semesters", 2),
            req.get("weekly_teaching_hours", 4),
            req.get("total_credits", 4),
            req.get("prerequisites", ""),
            req.get("difficulty", "Intermediate"),
            req.get("target_audience", ""),
            req.get("industry_domain", ""),
            req.get("required_technical_skills", ""),
            req.get("learning_methodology", ""),
            req.get("additional_instructions", ""),
            normalized.get("evaluation_strategy", ""),
            json.dumps(normalized.get("project_recommendations", [])),
            json.dumps(req.get("schedule_settings", {})),
        ),
    )

    _insert_structure_children(db, curriculum_id, normalized)

    for ref in rag_references or []:
        db.execute(
            """
            INSERT INTO curriculum_rag_references (
                curriculum_id, document_id, filename, title, source_engine, score, excerpt
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                curriculum_id,
                ref.get("document_id"),
                ref.get("filename", "reference"),
                ref.get("title", ""),
                ref.get("source_engine", "sqlite_keyword"),
                float(ref.get("score", 0.0)),
                ref.get("text", "")[:1000],
            ),
        )

    db.commit()
    full = get_curriculum_by_id(curriculum_id, user_id)
    create_version_snapshot(
        curriculum_id, 1, "Initial AI curriculum generation", full
    )
    return get_curriculum_by_id(curriculum_id, user_id)


def create_version_snapshot(
    curriculum_id: int, version_number: int, summary: str, snapshot_dict: dict
) -> None:
    db = get_db()
    clean_snapshot = dict(snapshot_dict)
    clean_snapshot.pop("versions", None)
    db.execute(
        """
        INSERT INTO curriculum_versions (curriculum_id, version_number, change_summary, snapshot_json)
        VALUES (?, ?, ?, ?)
        """,
        (curriculum_id, version_number, summary, json.dumps(clean_snapshot)),
    )
    db.commit()


def list_curricula(
    user_id: int, search: str = "", discipline: str = "", status: str = ""
) -> list[dict]:
    db = get_db()
    query = """
        SELECT c.*, co.description, co.num_semesters, co.total_credits,
               co.weekly_teaching_hours, co.difficulty, co.industry_domain
        FROM curricula c
        LEFT JOIN courses co ON co.curriculum_id = c.id
        WHERE c.user_id = ?
    """
    params: list = [user_id]
    if search:
        like = f"%{search}%"
        query += " AND (c.title LIKE ? OR c.discipline LIKE ? OR co.industry_domain LIKE ?)"
        params.extend([like, like, like])
    if discipline:
        query += " AND c.discipline LIKE ?"
        params.append(f"%{discipline}%")
    if status in {"draft", "published"}:
        query += " AND c.status = ?"
        params.append(status)

    query += " ORDER BY c.updated_at DESC, c.id DESC"
    rows = db.execute(query, tuple(params)).fetchall()
    return [dict(r) for r in rows]


def get_curriculum_by_id(curriculum_id: int, user_id: int) -> dict | None:
    db = get_db()
    row = db.execute(
        """
        SELECT c.*, co.course_name, co.description, co.objectives_json,
               co.duration, co.num_semesters, co.weekly_teaching_hours,
               co.total_credits, co.prerequisites, co.difficulty,
               co.target_audience, co.industry_domain,
               co.required_technical_skills, co.learning_methodology,
               co.additional_instructions, co.evaluation_strategy,
               co.project_recommendations_json, co.schedule_settings_json
        FROM curricula c
        LEFT JOIN courses co ON co.curriculum_id = c.id
        WHERE c.id = ? AND c.user_id = ?
        """,
        (curriculum_id, user_id),
    ).fetchone()
    if not row:
        return None

    data = dict(row)
    data["course_objectives"] = _loads(data.pop("objectives_json", "[]"), [])
    data["project_recommendations"] = _loads(
        data.pop("project_recommendations_json", "[]"), []
    )
    data["schedule_settings"] = _loads(
        data.pop("schedule_settings_json", "{}"), {}
    )

    sem_rows = db.execute(
        "SELECT * FROM semesters WHERE curriculum_id = ? ORDER BY semester_number, id",
        (curriculum_id,),
    ).fetchall()
    semesters = []
    for sem in sem_rows:
        sem_dict = dict(sem)
        sem_dict["schedule"] = _loads(sem_dict.pop("schedule_json", "{}"), {})
        mod_rows = db.execute(
            "SELECT * FROM modules WHERE semester_id = ? ORDER BY module_order, id",
            (sem["id"],),
        ).fetchall()
        modules = []
        for mod in mod_rows:
            mod_dict = dict(mod)
            topic_rows = db.execute(
                "SELECT * FROM topics WHERE module_id = ? ORDER BY topic_order, id",
                (mod["id"],),
            ).fetchall()
            topics = []
            for top in topic_rows:
                t_dict = dict(top)
                t_dict["subtopics"] = _loads(t_dict.pop("subtopics_json", "[]"), [])
                t_dict["practical_activities"] = _loads(
                    t_dict.pop("practical_activities_json", "[]"), []
                )
                t_dict["learning_resources"] = _loads(
                    t_dict.pop("learning_resources_json", "[]"), []
                )
                topics.append(t_dict)
            mod_dict["topics"] = topics
            modules.append(mod_dict)
        sem_dict["modules"] = modules
        semesters.append(sem_dict)
    data["semesters"] = semesters

    lo_rows = db.execute(
        "SELECT * FROM learning_outcomes WHERE curriculum_id = ? ORDER BY id",
        (curriculum_id,),
    ).fetchall()
    data["learning_outcomes"] = [dict(r) for r in lo_rows]

    ass_rows = db.execute(
        "SELECT * FROM assessments WHERE curriculum_id = ? ORDER BY id",
        (curriculum_id,),
    ).fetchall()
    assessments = []
    for a in ass_rows:
        a_dict = dict(a)
        a_dict["options"] = _loads(a_dict.pop("options_json", "[]"), [])
        a_dict["rubric"] = _loads(a_dict.pop("rubric_json", '""'), "")
        assessments.append(a_dict)
    data["assessments"] = assessments

    ind_row = db.execute(
        "SELECT * FROM industry_skills WHERE curriculum_id = ?",
        (curriculum_id,),
    ).fetchone()
    if ind_row:
        ind = dict(ind_row)
        data["industry_alignment"] = {
            "technical_skills": _loads(ind.get("technical_skills_json"), []),
            "emerging_technologies": _loads(ind.get("emerging_technologies_json"), []),
            "industry_applications": _loads(ind.get("industry_applications_json"), []),
            "recommended_tools": _loads(ind.get("recommended_tools_json"), []),
            "career_opportunities": _loads(ind.get("career_opportunities_json"), []),
            "skill_gap_analysis": ind.get("skill_gap_analysis", ""),
            "suggested_improvements": _loads(ind.get("suggested_improvements_json"), []),
            "is_ai_generated": bool(ind.get("is_ai_generated", 1)),
        }
    else:
        data["industry_alignment"] = {}

    ver_rows = db.execute(
        """
        SELECT id, curriculum_id, version_number, change_summary, created_at
        FROM curriculum_versions
        WHERE curriculum_id = ?
        ORDER BY version_number DESC, id DESC
        """,
        (curriculum_id,),
    ).fetchall()
    data["versions"] = [dict(v) for v in ver_rows]

    rag_rows = db.execute(
        "SELECT * FROM curriculum_rag_references WHERE curriculum_id = ? ORDER BY id",
        (curriculum_id,),
    ).fetchall()
    data["rag_references"] = [dict(r) for r in rag_rows]

    return data


def update_curriculum(curriculum_id: int, user_id: int, payload: dict) -> dict | None:
    existing = get_curriculum_by_id(curriculum_id, user_id)
    if not existing:
        return None

    db = get_db()
    new_version = existing["current_version"]
    create_ver = bool(payload.get("create_version"))
    if create_ver:
        new_version += 1

    status = payload.get("status", existing["status"])
    if status not in {"draft", "published"}:
        status = existing["status"]

    title = str(payload.get("title", existing["title"])).strip() or existing["title"]

    db.execute(
        """
        UPDATE curricula
        SET title = ?, discipline = ?, educational_level = ?, degree_program = ?,
            status = ?, current_version = ?, updated_at = datetime('now')
        WHERE id = ? AND user_id = ?
        """,
        (
            title,
            payload.get("discipline", existing["discipline"]),
            payload.get("educational_level", existing["educational_level"]),
            payload.get("degree_program", existing.get("degree_program", "")),
            status,
            new_version,
            curriculum_id,
            user_id,
        ),
    )

    db.execute(
        """
        UPDATE courses
        SET course_name = ?, description = ?, objectives_json = ?,
            evaluation_strategy = ?, project_recommendations_json = ?,
            schedule_settings_json = ?
        WHERE curriculum_id = ?
        """,
        (
            title,
            payload.get("description", existing.get("description", "")),
            json.dumps(
                payload.get("course_objectives", existing.get("course_objectives", []))
            ),
            payload.get("evaluation_strategy", existing.get("evaluation_strategy", "")),
            json.dumps(
                payload.get(
                    "project_recommendations",
                    existing.get("project_recommendations", []),
                )
            ),
            json.dumps(
                payload.get("schedule_settings", existing.get("schedule_settings", {}))
            ),
            curriculum_id,
        ),
    )

    # Replace hierarchical children atomically
    db.execute("DELETE FROM semesters WHERE curriculum_id = ?", (curriculum_id,))
    db.execute("DELETE FROM learning_outcomes WHERE curriculum_id = ?", (curriculum_id,))
    db.execute("DELETE FROM assessments WHERE curriculum_id = ?", (curriculum_id,))
    db.execute("DELETE FROM industry_skills WHERE curriculum_id = ?", (curriculum_id,))

    _insert_structure_children(
        db,
        curriculum_id,
        {
            "semesters": payload.get("semesters", existing.get("semesters", [])),
            "learning_outcomes": payload.get(
                "learning_outcomes", existing.get("learning_outcomes", [])
            ),
            "assessments": payload.get("assessments", existing.get("assessments", [])),
            "industry_alignment": payload.get(
                "industry_alignment", existing.get("industry_alignment", {})
            ),
        },
    )
    db.commit()

    updated = get_curriculum_by_id(curriculum_id, user_id)
    if create_ver and updated:
        create_version_snapshot(
            curriculum_id,
            new_version,
            str(payload.get("version_note") or f"Updated to v{new_version}"),
            updated,
        )
        updated = get_curriculum_by_id(curriculum_id, user_id)

    return updated


def delete_curriculum(curriculum_id: int, user_id: int) -> bool:
    db = get_db()
    cur = db.execute(
        "DELETE FROM curricula WHERE id = ? AND user_id = ?",
        (curriculum_id, user_id),
    )
    db.commit()
    return cur.rowcount > 0


def duplicate_curriculum(curriculum_id: int, user_id: int) -> dict | None:
    existing = get_curriculum_by_id(curriculum_id, user_id)
    if not existing:
        return None
    req = {
        "course_name": f"{existing['title']} (Copy)",
        "academic_discipline": existing["discipline"],
        "educational_level": existing["educational_level"],
        "degree_program": existing.get("degree_program", ""),
        "course_duration": existing.get("duration", ""),
        "schedule_settings": existing.get("schedule_settings", {}),
        "num_semesters": existing.get("num_semesters", 1),
        "weekly_teaching_hours": existing.get("weekly_teaching_hours", 4),
        "total_credits": existing.get("total_credits", 4),
        "prerequisites": existing.get("prerequisites", ""),
        "difficulty": existing.get("difficulty", "Intermediate"),
        "target_audience": existing.get("target_audience", ""),
        "industry_domain": existing.get("industry_domain", ""),
        "required_technical_skills": existing.get("required_technical_skills", ""),
        "learning_methodology": existing.get("learning_methodology", ""),
        "additional_instructions": existing.get("additional_instructions", ""),
    }
    normalized = {
        "course_overview": existing.get("description", ""),
        "course_objectives": existing.get("course_objectives", []),
        "evaluation_strategy": existing.get("evaluation_strategy", ""),
        "project_recommendations": existing.get("project_recommendations", []),
        "semesters": existing.get("semesters", []),
        "learning_outcomes": existing.get("learning_outcomes", []),
        "assessments": existing.get("assessments", []),
        "industry_alignment": existing.get("industry_alignment", {}),
    }
    return create_curriculum(
        user_id,
        req,
        normalized,
        existing.get("ai_model_used", ""),
        existing.get("rag_references", []),
    )


def restore_curriculum_version(
    curriculum_id: int, version_id: int, user_id: int
) -> dict | None:
    existing = get_curriculum_by_id(curriculum_id, user_id)
    if not existing:
        return None
    db = get_db()
    row = db.execute(
        """
        SELECT * FROM curriculum_versions
        WHERE id = ? AND curriculum_id = ?
        """,
        (version_id, curriculum_id),
    ).fetchone()
    if not row:
        return None
    snapshot = _loads(row["snapshot_json"], None)
    if not snapshot:
        return None
    snapshot["create_version"] = True
    snapshot["version_note"] = f"Restored from v{row['version_number']}"
    return update_curriculum(curriculum_id, user_id, snapshot)
