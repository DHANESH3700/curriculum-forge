def _ensure_list(val) -> list:
    if isinstance(val, list):
        return val
    if isinstance(val, str) and val.strip():
        return [val.strip()]
    return []


def _to_int(val, default: int = 0) -> int:
    try:
        return max(0, int(val))
    except (ValueError, TypeError):
        return default


def normalize_generated_curriculum(raw: dict, req: dict) -> dict:
    """Validate and normalize Groq-generated curriculum JSON before DB persistence."""
    if not isinstance(raw, dict):
        raw = {}

    semesters_in = _ensure_list(raw.get("semesters"))
    normalized_semesters = []
    for s_idx, sem in enumerate(semesters_in, start=1):
        if not isinstance(sem, dict):
            continue
        modules_in = _ensure_list(sem.get("modules"))
        normalized_modules = []
        for m_idx, mod in enumerate(modules_in, start=1):
            if not isinstance(mod, dict):
                continue
            topics_in = _ensure_list(mod.get("topics"))
            normalized_topics = []
            for t_idx, top in enumerate(topics_in, start=1):
                if not isinstance(top, dict):
                    continue
                normalized_topics.append(
                    {
                        "topic_order": t_idx,
                        "unit_name": str(top.get("unit_name") or f"Unit {s_idx}.{m_idx}.{t_idx}").strip(),
                        "title": str(top.get("title") or f"Topic {t_idx}").strip(),
                        "subtopics": [str(s).strip() for s in _ensure_list(top.get("subtopics")) if str(s).strip()],
                        "teaching_hours": _to_int(top.get("teaching_hours"), 2) or 2,
                        "practical_activities": [
                            str(a).strip() for a in _ensure_list(top.get("practical_activities")) if str(a).strip()
                        ],
                        "learning_resources": [
                            str(r).strip() for r in _ensure_list(top.get("learning_resources")) if str(r).strip()
                        ],
                    }
                )
            mod_hours = _to_int(mod.get("suggested_hours"), 0)
            if mod_hours == 0:
                mod_hours = sum(t["teaching_hours"] for t in normalized_topics) or 8
            normalized_modules.append(
                {
                    "module_order": m_idx,
                    "title": str(mod.get("title") or f"Module {m_idx}").strip(),
                    "description": str(mod.get("description") or "").strip(),
                    "suggested_hours": mod_hours,
                    "topics": normalized_topics,
                }
            )
        sem_hours = _to_int(sem.get("total_hours"), 0)
        if sem_hours == 0:
            sem_hours = sum(m["suggested_hours"] for m in normalized_modules) or 32
        normalized_semesters.append(
            {
                "semester_number": _to_int(sem.get("semester_number"), s_idx) or s_idx,
                "title": str(sem.get("title") or f"Semester {s_idx}").strip(),
                "summary": str(sem.get("summary") or "").strip(),
                "total_hours": sem_hours,
                "modules": normalized_modules,
            }
        )

    outcomes_in = _ensure_list(raw.get("learning_outcomes"))
    normalized_outcomes = []
    valid_blooms = {"Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"}
    for idx, lo in enumerate(outcomes_in, start=1):
        if not isinstance(lo, dict):
            continue
        o_type = str(lo.get("outcome_type") or "CLO").upper()
        if o_type not in {"CLO", "PLO"}:
            o_type = "CLO"
        bloom = str(lo.get("bloom_level") or "Apply").strip().title()
        if bloom not in valid_blooms:
            bloom = "Apply"
        statement = str(lo.get("statement") or "").strip()
        if not statement:
            continue
        normalized_outcomes.append(
            {
                "code": str(lo.get("code") or f"{o_type}-{idx}").strip(),
                "outcome_type": o_type,
                "bloom_level": bloom,
                "category": str(lo.get("category") or "Application-based").strip(),
                "statement": statement,
            }
        )

    assessments_in = _ensure_list(raw.get("assessments"))
    normalized_assessments = []
    for idx, item in enumerate(assessments_in, start=1):
        if not isinstance(item, dict):
            continue
        prompt = str(item.get("prompt") or "").strip()
        if not prompt:
            continue
        normalized_assessments.append(
            {
                "assessment_type": str(item.get("assessment_type") or "Assignment").strip(),
                "difficulty": str(item.get("difficulty") or req.get("difficulty", "Intermediate")).strip(),
                "title": str(item.get("title") or f"Assessment {idx}").strip(),
                "prompt": prompt,
                "options": [str(o).strip() for o in _ensure_list(item.get("options")) if str(o).strip()],
                "answer_key": str(item.get("answer_key") or "").strip(),
                "rubric": item.get("rubric") if item.get("rubric") is not None else "",
            }
        )

    ind = raw.get("industry_alignment") if isinstance(raw.get("industry_alignment"), dict) else {}
    normalized_industry = {
        "technical_skills": [str(x).strip() for x in _ensure_list(ind.get("technical_skills")) if str(x).strip()],
        "emerging_technologies": [str(x).strip() for x in _ensure_list(ind.get("emerging_technologies")) if str(x).strip()],
        "industry_applications": [str(x).strip() for x in _ensure_list(ind.get("industry_applications")) if str(x).strip()],
        "recommended_tools": [str(x).strip() for x in _ensure_list(ind.get("recommended_tools")) if str(x).strip()],
        "career_opportunities": [str(x).strip() for x in _ensure_list(ind.get("career_opportunities")) if str(x).strip()],
        "skill_gap_analysis": str(ind.get("skill_gap_analysis") or "").strip(),
        "suggested_improvements": [str(x).strip() for x in _ensure_list(ind.get("suggested_improvements")) if str(x).strip()],
        "is_ai_generated": True,
    }

    return {
        "course_overview": str(raw.get("course_overview") or f"Structured curriculum for {req['course_name']}.").strip(),
        "course_objectives": [str(x).strip() for x in _ensure_list(raw.get("course_objectives")) if str(x).strip()],
        "evaluation_strategy": str(raw.get("evaluation_strategy") or "Continuous assessment, lab deliverables, and final capstone evaluation.").strip(),
        "project_recommendations": [str(x).strip() for x in _ensure_list(raw.get("project_recommendations")) if str(x).strip()],
        "semesters": normalized_semesters,
        "learning_outcomes": normalized_outcomes,
        "assessments": normalized_assessments,
        "industry_alignment": normalized_industry,
    }
