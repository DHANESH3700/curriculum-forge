import re
from datetime import date, time

from app.services.course_catalog import normalize_academic_discipline

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
CLASS_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")


def validate_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def validate_password(password: str) -> str | None:
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if len(password) > 128:
        return "Password must not exceed 128 characters."
    return None


def validate_curriculum_input(data: dict) -> tuple[dict, str | None]:
    """Validate and sanitize curriculum requirements and schedule settings."""
    if not isinstance(data, dict):
        return {}, "Invalid JSON request body."

    course_name = str(data.get("course_name", "")).strip()
    raw_academic_discipline = str(data.get("academic_discipline", "")).strip()
    if not course_name:
        return {}, "Course name is required."
    if not raw_academic_discipline:
        return {}, "Academic discipline is required."
    academic_discipline = normalize_academic_discipline(raw_academic_discipline)
    if not academic_discipline:
        return {}, "Choose an academic discipline from the supported course catalog."

    duration_value = data.get(
        "semester_duration_weeks", data.get("course_duration", 16)
    )
    duration_match = re.fullmatch(
        r"\s*(\d{1,2})(?:\s*weeks?(?:\s+per\s+semester)?)?\s*",
        str(duration_value),
        re.IGNORECASE,
    )
    if not duration_match or not 1 <= int(duration_match.group()) <= 52:
        return {}, "Semester duration must be between 1 and 52 weeks."
    semester_duration_weeks = int(duration_match.group())

    start_date = str(data.get("semester_start_date") or date.today().isoformat()).strip()
    try:
        parsed_start_date = date.fromisoformat(start_date)
    except ValueError:
        return {}, "Semester start date must be a valid YYYY-MM-DD date."
    if parsed_start_date.isoformat() != start_date:
        return {}, "Semester start date must use YYYY-MM-DD format."

    holiday_region = str(data.get("holiday_region", "IN")).strip().upper()
    if not re.fullmatch(r"[A-Z]{2,3}(?:-[A-Z0-9]{1,3})?", holiday_region):
        return {}, "Holiday calendar must use an ISO region code, such as IN or IN-MH."

    raw_class_days = data.get("class_days", ["Monday", "Wednesday"])
    if not isinstance(raw_class_days, list):
        return {}, "Select one or more teaching days from Monday to Saturday."
    class_days = list(dict.fromkeys(str(day).strip().title() for day in raw_class_days))
    if not class_days or any(day not in CLASS_DAYS for day in class_days):
        return {}, "Select one or more teaching days from Monday to Saturday; Sundays are excluded."

    sessions_per_week = len(class_days)
    if "sessions_per_week" in data:
        try:
            requested_sessions = int(data["sessions_per_week"])
        except (ValueError, TypeError):
            return {}, "Sessions per week must be a whole number."
        if requested_sessions != sessions_per_week:
            return {}, "Choose exactly one class day for each weekly teaching session."

    class_start_time = str(data.get("class_start_time", "09:00")).strip()
    try:
        time.fromisoformat(class_start_time)
    except ValueError:
        return {}, "Class start time must use HH:MM 24-hour format."
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", class_start_time):
        return {}, "Class start time must use HH:MM 24-hour format."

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
        "course_duration": f"{semester_duration_weeks} Weeks per Semester",
        "semester_duration_weeks": semester_duration_weeks,
        "semester_start_date": start_date,
        "holiday_region": holiday_region,
        "class_days": class_days,
        "sessions_per_week": sessions_per_week,
        "class_start_time": class_start_time,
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
    if cleaned["weekly_teaching_hours"] > sessions_per_week * 8:
        return {}, "Increase classes per week so no class session exceeds 8 hours."
    return cleaned, None
