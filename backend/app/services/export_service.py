from io import BytesIO
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def _safe_str(val) -> str:
    return "" if val is None else str(val)


def _xml_escape(text: str) -> str:
    return (
        _safe_str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def export_curriculum_pdf(curriculum: dict) -> BytesIO:
    """Generate a professionally formatted academic curriculum PDF in memory."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=48,
        rightMargin=48,
        topMargin=54,
        bottomMargin=54,
        title=curriculum.get("title", "CurricuForge Curriculum"),
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CFTitle",
        parent=styles["Heading1"],
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "CFSubtitle",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#6b21a8"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "CFH2",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=12,
        spaceAfter=6,
    )
    h3_style = ParagraphStyle(
        "CFH3",
        parent=styles["Heading3"],
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#4c1d95"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "CFBody",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1f2937"),
        spaceAfter=4,
    )

    story = []
    story.append(Paragraph(_xml_escape(curriculum.get("title", "Curriculum")), title_style))
    meta_line = (
        f"{_xml_escape(curriculum.get('discipline'))} | "
        f"{_xml_escape(curriculum.get('educational_level'))} | "
        f"{_xml_escape(curriculum.get('degree_program'))} | "
        f"Credits: {curriculum.get('total_credits', 0)} | "
        f"Version v{curriculum.get('current_version', 1)}"
    )
    story.append(Paragraph(meta_line, subtitle_style))

    # Course Overview Table
    info_rows = [
        ["Duration", _safe_str(curriculum.get("duration")), "Weekly Hours", _safe_str(curriculum.get("weekly_teaching_hours"))],
        ["Difficulty", _safe_str(curriculum.get("difficulty")), "Semesters", _safe_str(curriculum.get("num_semesters"))],
        ["Target Audience", _safe_str(curriculum.get("target_audience")), "Industry Domain", _safe_str(curriculum.get("industry_domain"))],
        ["Prerequisites", _safe_str(curriculum.get("prerequisites") or "None"), "Methodology", _safe_str(curriculum.get("learning_methodology"))],
    ]
    info_table = Table(info_rows, colWidths=[95, 160, 95, 165])
    info_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f3f4f6")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#f3f4f6")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(info_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Course Description", h2_style))
    story.append(Paragraph(_xml_escape(curriculum.get("description", "")), body_style))

    if curriculum.get("course_objectives"):
        story.append(Paragraph("Course Objectives", h2_style))
        for obj in curriculum["course_objectives"]:
            story.append(Paragraph(f"• {_xml_escape(obj)}", body_style))

    if curriculum.get("evaluation_strategy"):
        story.append(Paragraph("Evaluation Strategy", h2_style))
        story.append(Paragraph(_xml_escape(curriculum["evaluation_strategy"]), body_style))

    # Learning Outcomes
    outcomes = curriculum.get("learning_outcomes", [])
    if outcomes:
        story.append(Paragraph("Learning Outcomes (Bloom's Taxonomy)", h2_style))
        lo_rows = [["Code", "Type", "Bloom's Level", "Category", "Outcome Statement"]]
        for lo in outcomes:
            lo_rows.append(
                [
                    Paragraph(_xml_escape(lo.get("code")), body_style),
                    Paragraph(_xml_escape(lo.get("outcome_type")), body_style),
                    Paragraph(_xml_escape(lo.get("bloom_level")), body_style),
                    Paragraph(_xml_escape(lo.get("category")), body_style),
                    Paragraph(_xml_escape(lo.get("statement")), body_style),
                ]
            )
        lo_table = Table(lo_rows, colWidths=[50, 40, 75, 85, 265])
        lo_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d1d5db")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(lo_table)

    # Semester Structure
    semesters = curriculum.get("semesters", [])
    if semesters:
        story.append(Paragraph("Semester-Wise Curriculum Structure", h2_style))
        for sem in semesters:
            story.append(
                Paragraph(
                    f"Semester {sem.get('semester_number')}: {_xml_escape(sem.get('title'))} ({sem.get('total_hours', 0)} hrs)",
                    h3_style,
                )
            )
            if sem.get("summary"):
                story.append(Paragraph(_xml_escape(sem["summary"]), body_style))
            for mod in sem.get("modules", []):
                story.append(
                    Paragraph(
                        f"<b>Module: {_xml_escape(mod.get('title'))}</b> ({mod.get('suggested_hours', 0)} hrs)",
                        body_style,
                    )
                )
                for top in mod.get("topics", []):
                    unit = f"{top.get('unit_name')}: " if top.get("unit_name") else ""
                    sub = f" — Subtopics: {', '.join(top.get('subtopics', []))}" if top.get("subtopics") else ""
                    labs = f" | Labs: {', '.join(top.get('practical_activities', []))}" if top.get("practical_activities") else ""
                    story.append(
                        Paragraph(
                            f"• {_xml_escape(unit + top.get('title', ''))} ({top.get('teaching_hours', 0)}h){_xml_escape(sub + labs)}",
                            body_style,
                        )
                    )

    # Assessments
    assessments = curriculum.get("assessments", [])
    if assessments:
        story.append(Paragraph("Assessment Plan &amp; Rubrics", h2_style))
        for idx, ass in enumerate(assessments, start=1):
            story.append(
                Paragraph(
                    f"<b>{idx}. [{_xml_escape(ass.get('assessment_type'))} - {_xml_escape(ass.get('difficulty'))}] {_xml_escape(ass.get('title'))}</b>",
                    body_style,
                )
            )
            story.append(Paragraph(_xml_escape(ass.get("prompt")), body_style))
            if ass.get("rubric"):
                story.append(
                    Paragraph(f"<i>Rubric:</i> {_xml_escape(ass.get('rubric'))}", body_style)
                )

    # Industry Alignment
    ind = curriculum.get("industry_alignment") or {}
    if ind:
        story.append(Paragraph("Industry Alignment (AI Advisory Recommendations)", h2_style))
        for label, key in [
            ("Technical Skills", "technical_skills"),
            ("Emerging Technologies", "emerging_technologies"),
            ("Recommended Tools", "recommended_tools"),
            ("Career Opportunities", "career_opportunities"),
        ]:
            items = ind.get(key) or []
            if items:
                story.append(
                    Paragraph(f"<b>{label}:</b> {_xml_escape(', '.join(items))}", body_style)
                )
        if ind.get("skill_gap_analysis"):
            story.append(
                Paragraph(f"<b>Skill Gap Analysis:</b> {_xml_escape(ind['skill_gap_analysis'])}", body_style)
            )

    doc.build(story)
    buffer.seek(0)
    return buffer


def export_curriculum_docx(curriculum: dict) -> BytesIO:
    """Generate a professionally formatted academic curriculum DOCX in memory."""
    doc = Document()

    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)

    title_p = doc.add_heading(curriculum.get("title", "Curriculum"), level=0)
    if title_p.runs:
        title_p.runs[0].font.color.rgb = RGBColor(49, 46, 129)

    sub = doc.add_paragraph(
        f"{curriculum.get('discipline', '')}  |  "
        f"{curriculum.get('educational_level', '')}  |  "
        f"{curriculum.get('degree_program', '')}  |  "
        f"{curriculum.get('total_credits', 0)} Credits  |  "
        f"Version v{curriculum.get('current_version', 1)}"
    )
    if sub.runs:
        sub.runs[0].font.color.rgb = RGBColor(107, 33, 168)
        sub.runs[0].font.size = Pt(10)

    doc.add_heading("Course Overview", level=1)
    doc.add_paragraph(curriculum.get("description", ""))

    meta_table = doc.add_table(rows=4, cols=2)
    meta_table.style = "Light Grid Accent 1"
    meta_pairs = [
        ("Duration & Weekly Hours", f"{curriculum.get('duration', '')} ({curriculum.get('weekly_teaching_hours', 0)} hrs/week)"),
        ("Difficulty & Audience", f"{curriculum.get('difficulty', '')} — {curriculum.get('target_audience', '')}"),
        ("Prerequisites", curriculum.get("prerequisites") or "None"),
        ("Learning Methodology", curriculum.get("learning_methodology", "")),
    ]
    for row, (k, v) in zip(meta_table.rows, meta_pairs):
        row.cells[0].text = k
        row.cells[1].text = _safe_str(v)

    if curriculum.get("course_objectives"):
        doc.add_heading("Course Objectives", level=1)
        for obj in curriculum["course_objectives"]:
            doc.add_paragraph(obj, style="List Bullet")

    if curriculum.get("evaluation_strategy"):
        doc.add_heading("Evaluation Strategy", level=1)
        doc.add_paragraph(curriculum["evaluation_strategy"])

    outcomes = curriculum.get("learning_outcomes", [])
    if outcomes:
        doc.add_heading("Learning Outcomes (Bloom's Taxonomy)", level=1)
        table = doc.add_table(rows=1, cols=5)
        table.style = "Light Grid Accent 1"
        hdr = table.rows[0].cells
        hdr[0].text = "Code"
        hdr[1].text = "Type"
        hdr[2].text = "Bloom's Level"
        hdr[3].text = "Category"
        hdr[4].text = "Statement"
        for lo in outcomes:
            cells = table.add_row().cells
            cells[0].text = _safe_str(lo.get("code"))
            cells[1].text = _safe_str(lo.get("outcome_type"))
            cells[2].text = _safe_str(lo.get("bloom_level"))
            cells[3].text = _safe_str(lo.get("category"))
            cells[4].text = _safe_str(lo.get("statement"))

    semesters = curriculum.get("semesters", [])
    if semesters:
        doc.add_heading("Semester-Wise Curriculum Structure", level=1)
        for sem in semesters:
            doc.add_heading(
                f"Semester {sem.get('semester_number')}: {sem.get('title')} ({sem.get('total_hours', 0)} hrs)",
                level=2,
            )
            if sem.get("summary"):
                doc.add_paragraph(sem["summary"])
            for mod in sem.get("modules", []):
                doc.add_heading(
                    f"{mod.get('title')} ({mod.get('suggested_hours', 0)} hrs)",
                    level=3,
                )
                if mod.get("description"):
                    doc.add_paragraph(mod["description"])
                for top in mod.get("topics", []):
                    unit = f"{top.get('unit_name')}: " if top.get("unit_name") else ""
                    p = doc.add_paragraph(
                        f"{unit}{top.get('title', '')} ({top.get('teaching_hours', 0)} hrs)",
                        style="List Bullet",
                    )
                    if top.get("subtopics"):
                        p.add_run(f"\n  Subtopics: {', '.join(top['subtopics'])}")
                    if top.get("practical_activities"):
                        p.add_run(f"\n  Practical Labs: {', '.join(top['practical_activities'])}")
                    if top.get("learning_resources"):
                        p.add_run(f"\n  Resources: {', '.join(top['learning_resources'])}")

    assessments = curriculum.get("assessments", [])
    if assessments:
        doc.add_heading("Assessments & Rubrics", level=1)
        for idx, ass in enumerate(assessments, start=1):
            doc.add_heading(
                f"{idx}. {ass.get('title')} ({ass.get('assessment_type')} — {ass.get('difficulty')})",
                level=2,
            )
            doc.add_paragraph(ass.get("prompt", ""))
            if ass.get("options"):
                for opt in ass["options"]:
                    doc.add_paragraph(opt, style="List Bullet")
            if ass.get("rubric"):
                doc.add_paragraph(f"Rubric: {ass['rubric']}")

    ind = curriculum.get("industry_alignment") or {}
    if ind:
        doc.add_heading("Industry Alignment (AI Advisory Recommendations)", level=1)
        for label, key in [
            ("Technical Skills", "technical_skills"),
            ("Emerging Technologies", "emerging_technologies"),
            ("Industry Applications", "industry_applications"),
            ("Recommended Tools", "recommended_tools"),
            ("Career Opportunities", "career_opportunities"),
        ]:
            items = ind.get(key) or []
            if items:
                doc.add_paragraph(f"{label}: {', '.join(items)}")
        if ind.get("skill_gap_analysis"):
            doc.add_paragraph(f"Skill Gap Analysis: {ind['skill_gap_analysis']}")

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
