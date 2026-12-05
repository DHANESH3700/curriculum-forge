import re

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def validate_password(password: str) -> str | None:
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if len(password) > 128:
        return "Password must not exceed 128 characters."
    return None


def validate_curriculum_input(data: dict) -> tuple[dict, str | None]:
    """Validate and sanitize the 15 curriculum generation fields."""
    if not isinstance(data, dict):
        return {}, "Invalid JSON request body."

    course_name = str(data.get("course_name", "")).strip()
    academic_discipline = str(data.get("academic_discipline", "")).strip()
    if not course_name:
        return {}, "Course name is required."
    if not academic_discipline:
        return {}, "Academic discipline is required."

    def clamp_int(key: str, default: int, minimum: int, maximum: int) -> int:
        try:
            val = int(data.get(key, default))
        except (ValueError, TypeError):
            val = default
        return max(minimum, min(maximum, val))

    cleaned = {
        "course_name": course_name[:200],
        "academic_discipline": academic_discipline[:150],
        "educational_level": str(data.get("educational_level", "Undergraduate")).strip()[:100] or "Undergraduate",
        "degree_program": str(data.get("degree_program", "B.S. / B.Tech")).strip()[:120],
        "course_duration": str(data.get("course_duration", "16 Weeks")).strip()[:100],
        "num_semesters": clamp_int("num_semesters", 2, 1, 8),
        "weekly_teaching_hours": clamp_int("weekly_teaching_hours", 4, 1, 40),
        "total_credits": clamp_int("total_credits", 4, 1, 60),
        "prerequisites": str(data.get("prerequisites", "")).strip()[:500],
        "difficulty": str(data.get("difficulty", "Intermediate")).strip()[:80] or "Intermediate",
        "target_audience": str(data.get("target_audience", "")).strip()[:300],
        "industry_domain": str(data.get("industry_domain", "")).strip()[:200],
        "required_technical_skills": str(data.get("required_technical_skills", "")).strip()[:500],
        "learning_methodology": str(data.get("learning_methodology", "Project-Based Learning")).strip()[:200],
        "additional_instructions": str(data.get("additional_instructions", "")).strip()[:1500],
        "use_rag": bool(data.get("use_rag", True)),
        "rag_engine": str(data.get("rag_engine", "both")).lower()
        if str(data.get("rag_engine", "both")).lower() in {"chroma", "faiss", "both"}
        else "both",
    }
    return cleaned, None
