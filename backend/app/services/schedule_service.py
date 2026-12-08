import re
from datetime import date, datetime, time, timedelta

import holidays


DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
REGION_PATTERN = re.compile(r"^[A-Z]{2,3}(?:-[A-Z0-9]{1,3})?$")


class ScheduleConfigError(ValueError):
    """Raised when the requested academic calendar cannot be constructed."""


def _holiday_calendar(region: str, years: range | list[int]):
    if not REGION_PATTERN.fullmatch(region):
        raise ScheduleConfigError(
            "Use an ISO holiday calendar code such as IN, IN-MH, or US-CA."
        )

    country = region.split("-", 1)[0]
    if country not in holidays.list_supported_countries():
        raise ScheduleConfigError(f"Unsupported holiday calendar country: {country}.")

    subdivision = region.split("-", 1)[1] if "-" in region else None
    try:
        return holidays.country_holidays(
            country, subdiv=subdivision, years=years, observed=True
        )
    except (NotImplementedError, ValueError) as exc:
        raise ScheduleConfigError(
            f"Unsupported holiday calendar region: {region}."
        ) from exc


def validate_holiday_region(region: str) -> None:
    _holiday_calendar(region, [date.today().year])


def _topic_labels(semester: dict, total_hours: int, start_hour: float, end_hour: float):
    weighted_topics = []
    for module in semester.get("modules", []):
        for topic in module.get("topics", []):
            weight = max(1, int(topic.get("teaching_hours") or 1))
            weighted_topics.append(
                (
                    module.get("title", "Module"),
                    topic.get("title", "Topic"),
                    weight,
                )
            )

    if not weighted_topics:
        return [{"module": semester.get("title", "Semester"), "topic": "Course session"}]

    total_weight = sum(item[2] for item in weighted_topics)
    labels = []
    cursor = 0.0
    for module, topic, weight in weighted_topics:
        topic_end = cursor + total_hours * weight / total_weight
        if cursor < end_hour and topic_end > start_hour:
            labels.append({"module": module, "topic": topic})
        cursor = topic_end
    return labels or [{"module": semester.get("title", "Semester"), "topic": "Course session"}]


def generate_semester_schedules(semesters: list[dict], settings: dict) -> list[dict]:
    """Create dated class sessions, extending the term around Sundays and holidays."""
    region = settings["holiday_region"]
    first_start = date.fromisoformat(settings["semester_start_date"])
    duration_weeks = settings["semester_duration_weeks"]
    weekly_hours = settings["weekly_teaching_hours"]
    sessions_per_week = settings["sessions_per_week"]
    class_days = settings["class_days"]
    start_time = time.fromisoformat(settings["class_start_time"])

    max_weeks = duration_weeks * max(1, len(semesters))
    final_year = first_start.year + (max_weeks + 51) // 52 + 1
    holiday_calendar = _holiday_calendar(region, range(first_start.year, final_year + 1))

    total_minutes, extra_minutes = divmod(weekly_hours * 60, sessions_per_week)
    session_weekdays = {DAY_NAMES.index(day) for day in class_days[:sessions_per_week]}
    results = []
    next_start = first_start

    for semester in semesters:
        target_sessions = duration_weeks * sessions_per_week
        target_hours = duration_weeks * weekly_hours
        semester_start = next_start
        cursor = next_start
        sessions = []
        skipped_holidays = {}

        while len(sessions) < target_sessions:
            if cursor.weekday() in session_weekdays and cursor.weekday() != 6:
                holiday_name = holiday_calendar.get(cursor)
                if holiday_name:
                    skipped_holidays[cursor.isoformat()] = str(holiday_name)
                else:
                    session_index = len(sessions)
                    duration = total_minutes + (
                        1 if session_index % sessions_per_week < extra_minutes else 0
                    )
                    elapsed_hours = weekly_hours * session_index / sessions_per_week
                    end_hours = elapsed_hours + duration / 60
                    labels = _topic_labels(
                        semester, target_hours, elapsed_hours, end_hours
                    )
                    start_at = datetime.combine(cursor, start_time)
                    end_at = start_at + timedelta(minutes=duration)
                    sessions.append(
                        {
                            "session_number": session_index + 1,
                            "date": cursor.isoformat(),
                            "weekday": cursor.strftime("%A"),
                            "start_time": start_at.strftime("%H:%M"),
                            "end_time": end_at.strftime("%H:%M"),
                            "duration_hours": round(duration / 60, 2),
                            "week_number": (cursor - semester_start).days // 7 + 1,
                            "topics": labels,
                        }
                    )
            cursor += timedelta(days=1)

        end_date = date.fromisoformat(sessions[-1]["date"])
        schedule = {
            "region": region,
            "duration_weeks": duration_weeks,
            "weekly_teaching_hours": weekly_hours,
            "sessions_per_week": sessions_per_week,
            "start_date": sessions[0]["date"],
            "end_date": end_date.isoformat(),
            "scheduled_hours": round(sum(item["duration_hours"] for item in sessions), 2),
            "skipped_holidays": [
                {"date": holiday_date, "name": name}
                for holiday_date, name in sorted(skipped_holidays.items())
            ],
            "sessions": sessions,
        }
        semester["total_hours"] = target_hours
        semester["schedule"] = schedule
        results.append(semester)
        next_start = end_date + timedelta(days=1)

    return results
