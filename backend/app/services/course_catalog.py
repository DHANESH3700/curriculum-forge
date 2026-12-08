import re


_CSE_AI_ML = (
    "Computer Science and Engineering - Specialization in "
    "Artificial Intelligence and Machine Learning"
)
_CSE_DATA_SCIENCE = "Computer Science and Engineering - Specialization in Data Science"

ACADEMIC_DISCIPLINES = (
    "Computer Science and Engineering",
    "Information Technology",
    "Electronics and Communication Engineering",
    _CSE_AI_ML,
    _CSE_DATA_SCIENCE,
    "Mechanical Engineering",
    "Electrical and Electronics Engineering",
    "Civil Engineering",
    "Master of Business Administration",
    "M.Tech. - Machine Design",
    "M.Tech. - Microwave and Communication Engineering",
)

CATALOG_INSTITUTION = "Prasad V. Potluri Siddhartha Institute of Technology"
CATALOG_SOURCE_URL = "https://www.pvpsiddhartha.ac.in/curriculumsyllabus_n.html"
CATALOG_CHECKED_AT = "2026-12-08"


def _normalize_label(value: str) -> str:
    return re.sub(r"\s+", " ", value.replace("&", "and").strip()).casefold()


_DISCIPLINE_LOOKUP = {
    _normalize_label(discipline): discipline for discipline in ACADEMIC_DISCIPLINES
}
_DISCIPLINE_LOOKUP.update(
    {
        _normalize_label(alias): canonical
        for alias, canonical in {
            "CS": "Computer Science and Engineering",
            "Computer Science": "Computer Science and Engineering",
            "CSE": "Computer Science and Engineering",
            "IT": "Information Technology",
            "CSE (AI & ML)": _CSE_AI_ML,
            "AI & ML": _CSE_AI_ML,
            "Artificial Intelligence and Machine Learning": _CSE_AI_ML,
            "Artificial Intelligence": _CSE_AI_ML,
            "CSE (Data Science)": _CSE_DATA_SCIENCE,
            "Data Science": _CSE_DATA_SCIENCE,
            "Mechanical": "Mechanical Engineering",
            "Electrical": "Electrical and Electronics Engineering",
            "Electrical Engineering": "Electrical and Electronics Engineering",
            "EEE": "Electrical and Electronics Engineering",
            "ECE": "Electronics and Communication Engineering",
            "Electronics & Communication Engineering": "Electronics and Communication Engineering",
            "Civil": "Civil Engineering",
            "MBA": "Master of Business Administration",
            "Machine Design": "M.Tech. - Machine Design",
            "M.Tech Machine Design": "M.Tech. - Machine Design",
            "M.Tech Microwave & Communication Engineering": (
                "M.Tech. - Microwave and Communication Engineering"
            ),
            "Microwave and Communication Engineering": (
                "M.Tech. - Microwave and Communication Engineering"
            ),
        }.items()
    }
)


def normalize_academic_discipline(value: str) -> str | None:
    """Return a canonical catalog discipline, or None when it is unsupported."""
    return _DISCIPLINE_LOOKUP.get(_normalize_label(value))
