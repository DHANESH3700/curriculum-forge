from io import BytesIO
import re
import xml.etree.ElementTree as ET
import zipfile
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


def _pdf_safe_text(val) -> str:
    return _safe_str(val).replace("\u2011", "-")


def _xml_escape(text: str) -> str:
    return (
        _pdf_safe_text(text)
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
        ["Duration", _pdf_safe_text(curriculum.get("duration")), "Weekly Hours", _pdf_safe_text(curriculum.get("weekly_teaching_hours"))],
        ["Difficulty", _pdf_safe_text(curriculum.get("difficulty")), "Semesters", _pdf_safe_text(curriculum.get("num_semesters"))],
        ["Target Audience", _pdf_safe_text(curriculum.get("target_audience")), "Industry Domain", _pdf_safe_text(curriculum.get("industry_domain"))],
        ["Prerequisites", _pdf_safe_text(curriculum.get("prerequisites") or "None"), "Methodology", _pdf_safe_text(curriculum.get("learning_methodology"))],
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
            schedule = sem.get("schedule", {})
            if schedule.get("sessions"):
                story.append(
                    Paragraph(
                        f"Calendar Timetable: {_xml_escape(schedule.get('start_date'))} to "
                        f"{_xml_escape(schedule.get('end_date'))} "
                        f"({_xml_escape(schedule.get('region'))})",
                        h3_style,
                    )
                )
                schedule_rows = [["Class", "Date", "Day", "Time", "Hours", "Topics"]]
                for session in schedule["sessions"]:
                    lesson = "; ".join(
                        f"{item.get('module', '')}: {item.get('topic', '')}"
                        for item in session.get("topics", [])
                    )
                    schedule_rows.append(
                        [
                            _pdf_safe_text(session.get("session_number")),
                            _pdf_safe_text(session.get("date")),
                            _pdf_safe_text(session.get("weekday")),
                            f"{_pdf_safe_text(session.get('start_time'))}–{_pdf_safe_text(session.get('end_time'))}",
                            _pdf_safe_text(session.get("duration_hours")),
                            Paragraph(_xml_escape(lesson), body_style),
                        ]
                    )
                schedule_table = Table(
                    schedule_rows,
                    colWidths=[35, 67, 55, 85, 38, 236],
                    repeatRows=1,
                )
                schedule_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#312e81")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d1d5db")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("PADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                story.append(schedule_table)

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


def export_question_bank_pdf(
    curriculum: dict, semester: dict, question_bank: dict
) -> BytesIO:
    """Create a printable semester question bank PDF."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=48,
        rightMargin=48,
        topMargin=54,
        bottomMargin=54,
        title=f"{curriculum.get('title', 'Curriculum')} Question Bank",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "QuestionBankTitle",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "QuestionBankSection",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=14,
        spaceAfter=7,
    )
    question_style = ParagraphStyle(
        "QuestionBankQuestion",
        parent=styles["Normal"],
        fontSize=9.5,
        leading=13,
        spaceAfter=3,
    )
    meta_style = ParagraphStyle(
        "QuestionBankMeta",
        parent=styles["Normal"],
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#4b5563"),
        spaceAfter=12,
    )

    pattern = question_bank.get("pattern", {})
    story = [
        Paragraph(_xml_escape(curriculum.get("title", "Question Bank")), title_style),
        Paragraph(
            _xml_escape(
                f"{curriculum.get('discipline', '')} | Semester "
                f"{semester.get('semester_number', '')}: {semester.get('title', '')}"
            ),
            meta_style,
        ),
        Paragraph(
            _xml_escape(
                f"Semester examination: {pattern.get('total_marks', 70)} marks. "
                f"Short answers: {pattern.get('short_question_count', 10)} x "
                f"{pattern.get('short_marks_each', 2)} = "
                f"{pattern.get('short_section_marks', 20)} marks. "
                f"Long answers: attempt {pattern.get('long_attempt_count', 5)} "
                f"from the bank, {pattern.get('long_question_marks', 10)} marks each "
                f"= {pattern.get('long_section_marks', 50)} marks."
            ),
            meta_style,
        ),
    ]

    sections = [
        ("Section A - Short Answer Questions (2 marks each)", "short_questions"),
        ("Section B - Long Answer Questions (10 marks each)", "long_questions"),
        ("Practical Question Bank (10 marks each)", "practical_questions"),
    ]
    for heading, key in sections:
        questions = question_bank.get(key, [])
        if not questions:
            continue
        story.append(Paragraph(heading, section_style))
        for item in questions:
            chapter = _xml_escape(item.get("chapter", ""))
            question = _xml_escape(item.get("question", ""))
            marks = _xml_escape(item.get("marks", ""))
            story.append(
                Paragraph(
                    f"<b>{item.get('number', '')}.</b> {question} "
                    f"<b>[{marks} marks]</b><br/><font color='#6b7280'>"
                    f"Chapter: {chapter}</font>",
                    question_style,
                )
            )
            if item.get("practical_type"):
                story.append(
                    Paragraph(
                        f"<i>Practical type: {_xml_escape(item['practical_type'])}</i>",
                        question_style,
                    )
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
            schedule = sem.get("schedule", {})
            if schedule.get("sessions"):
                doc.add_heading(
                    f"Calendar Timetable ({schedule.get('start_date')} to "
                    f"{schedule.get('end_date')}, {schedule.get('region')})",
                    level=3,
                )
                table = doc.add_table(rows=1, cols=6)
                table.style = "Light Grid Accent 1"
                for cell, heading in zip(
                    table.rows[0].cells,
                    ("Class", "Date", "Day", "Time", "Hours", "Topics"),
                ):
                    cell.text = heading
                for session in schedule["sessions"]:
                    cells = table.add_row().cells
                    lesson = "; ".join(
                        f"{item.get('module', '')}: {item.get('topic', '')}"
                        for item in session.get("topics", [])
                    )
                    values = (
                        session.get("session_number"),
                        session.get("date"),
                        session.get("weekday"),
                        f"{session.get('start_time')}–{session.get('end_time')}",
                        session.get("duration_hours"),
                        lesson,
                    )
                    for cell, value in zip(cells, values):
                        cell.text = _safe_str(value)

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


def export_exam_paper_pdf(
    curriculum: dict, paper: dict, include_answers: bool = False
) -> BytesIO:
    """Render a saved exam paper or its separate instructor answer key."""
    buffer = BytesIO()
    title = paper.get("title", "Semester Exam")
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=48,
        rightMargin=48,
        topMargin=54,
        bottomMargin=54,
        title=f"{title} {'Answer Key' if include_answers else 'Question Paper'}",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ExamPaperTitle",
        parent=styles["Heading1"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "ExamPaperSection",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#312e81"),
        spaceBefore=14,
        spaceAfter=7,
    )
    body_style = ParagraphStyle(
        "ExamPaperBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        spaceAfter=8,
    )
    heading = "Instructor Answer Key" if include_answers else "Semester Examination"
    story = [
        Paragraph(_xml_escape(curriculum.get("title", "Curriculum")), title_style),
        Paragraph(
            _xml_escape(
                f"{heading} — {title} — Semester {paper.get('semester_number', '')} "
                f"— Total: {paper.get('total_marks', 70)} marks"
            ),
            body_style,
        ),
    ]
    for section in paper.get("sections", []):
        story.append(Paragraph(_xml_escape(section.get("title", "")), section_style))
        for item in section.get("questions", []):
            story.append(
                Paragraph(
                    f"<b>{item.get('number', '')}.</b> "
                    f"{_xml_escape(item.get('question', ''))} "
                    f"<b>[{_xml_escape(item.get('marks', ''))} marks]</b><br/>"
                    f"<font color='#6b7280'>Chapter: "
                    f"{_xml_escape(item.get('chapter', ''))}</font>",
                    body_style,
                )
            )
            if include_answers:
                outline = item.get("answer_outline")
                if not outline:
                    outline = "No answer outline is available; add and save one in the question bank."
                story.append(
                    Paragraph(
                        f"<b>Expected points:</b> {_xml_escape(outline)}",
                        body_style,
                    )
                )
    doc.build(story)
    buffer.seek(0)
    return buffer


def export_moodle_question_xml(
    curriculum: dict, question_bank: dict
) -> BytesIO:
    """Export a semester question bank as Moodle-importable XML."""
    root = ET.Element("quiz")
    course_name = curriculum.get("title", "Course")
    sections = [
        ("Short Answer", question_bank.get("short_questions", [])),
        ("Long Answer", question_bank.get("long_questions", [])),
        ("Practical", question_bank.get("practical_questions", [])),
    ]
    for section_name, questions in sections:
        for item in questions:
            question = ET.SubElement(root, "question", {"type": "essay"})
            name = ET.SubElement(question, "name")
            ET.SubElement(name, "text").text = (
                f"{course_name} - {section_name} {item.get('number', '')}"
            )
            question_text = ET.SubElement(question, "questiontext", {"format": "html"})
            ET.SubElement(question_text, "text").text = (
                f"{_xml_escape(item.get('question', ''))}<br/>"
                f"<em>Chapter: {_xml_escape(item.get('chapter', ''))}</em>"
            )
            ET.SubElement(question, "defaultgrade").text = str(item.get("marks", 0))
            ET.SubElement(question, "penalty").text = "0"
            ET.SubElement(question, "hidden").text = "0"
            ET.SubElement(question, "responseformat").text = "editor"
            ET.SubElement(question, "responserequired").text = "1"
            ET.SubElement(question, "responsefieldlines").text = "10"
            ET.SubElement(question, "attachments").text = "0"
            ET.SubElement(question, "generalfeedback", {"format": "html"}).append(
                ET.Element("text")
            )
            grader_info = ET.SubElement(question, "graderinfo", {"format": "html"})
            ET.SubElement(grader_info, "text")
    buffer = BytesIO(
        ET.tostring(root, encoding="utf-8", xml_declaration=True)
    )
    buffer.seek(0)
    return buffer


def export_canvas_qti_package(
    curriculum: dict, question_bank: dict, semester_number: int
) -> BytesIO:
    """Package the question bank as a Canvas-importable QTI 1.2 assessment ZIP."""
    qti_namespace = "http://www.imsglobal.org/xsd/ims_qtiasiv1p2"
    qti_schema = "http://www.imsglobal.org/xsd/ims_qtiasiv1p2p1.xsd"
    manifest_namespace = "http://www.imsglobal.org/xsd/imscp_v1p1"
    xsi_namespace = "http://www.w3.org/2001/XMLSchema-instance"
    ET.register_namespace("", qti_namespace)
    ET.register_namespace("xsi", xsi_namespace)

    def qname(namespace: str, name: str) -> str:
        return f"{{{namespace}}}{name}"

    safe_title = re.sub(
        r"[^A-Za-z0-9]+", "_", str(curriculum.get("title", "course"))
    ).strip("_") or "course"
    assessment_id = f"{safe_title}_semester_{semester_number}"
    assessment_root = ET.Element(
        qname(qti_namespace, "questestinterop"),
        {
            qname(xsi_namespace, "schemaLocation"): (
                f"{qti_namespace} {qti_schema}"
            )
        },
    )
    assessment = ET.SubElement(
        assessment_root,
        qname(qti_namespace, "assessment"),
        {
            "ident": assessment_id,
            "title": f"{curriculum.get('title', 'Course')} - Semester {semester_number}",
        },
    )
    section = ET.SubElement(
        assessment,
        qname(qti_namespace, "section"),
        {"ident": f"{assessment_id}_question_bank"},
    )

    sections = [
        ("Short Answer", question_bank.get("short_questions", [])),
        ("Long Answer", question_bank.get("long_questions", [])),
        ("Practical", question_bank.get("practical_questions", [])),
    ]
    for section_name, questions in sections:
        for item in questions:
            question_id = f"{section_name.lower().replace(' ', '_')}_{item.get('number', 0)}"
            qti_item = ET.SubElement(
                section,
                qname(qti_namespace, "item"),
                {
                    "ident": question_id,
                    "title": f"{section_name} {item.get('number', '')}",
                },
            )
            item_metadata = ET.SubElement(
                qti_item, qname(qti_namespace, "itemmetadata")
            )
            qti_metadata = ET.SubElement(
                item_metadata, qname(qti_namespace, "qtimetadata")
            )
            for label, value in (
                ("question_type", "essay_question"),
                ("points_possible", str(item.get("marks", 0))),
                ("assessment_question_identifierref", question_id),
            ):
                field = ET.SubElement(
                    qti_metadata, qname(qti_namespace, "qtimetadatafield")
                )
                ET.SubElement(
                    field, qname(qti_namespace, "fieldlabel")
                ).text = label
                ET.SubElement(
                    field, qname(qti_namespace, "fieldentry")
                ).text = value

            presentation = ET.SubElement(qti_item, qname(qti_namespace, "presentation"))
            material = ET.SubElement(presentation, qname(qti_namespace, "material"))
            question_text = ET.SubElement(
                material,
                qname(qti_namespace, "mattext"),
                {"texttype": "text/plain"},
            )
            question_text.text = (
                f"{item.get('question', '')}\nChapter: {item.get('chapter', '')}"
            )
            response = ET.SubElement(
                presentation,
                qname(qti_namespace, "response_str"),
                {"ident": f"{question_id}_response", "rcardinality": "Single"},
            )
            render = ET.SubElement(response, qname(qti_namespace, "render_fib"))
            ET.SubElement(
                render,
                qname(qti_namespace, "response_label"),
                {"ident": "response"},
            )

            processing = ET.SubElement(qti_item, qname(qti_namespace, "resprocessing"))
            outcomes = ET.SubElement(processing, qname(qti_namespace, "outcomes"))
            ET.SubElement(
                outcomes,
                qname(qti_namespace, "decvar"),
                {
                    "varname": "SCORE",
                    "vartype": "Decimal",
                    "minvalue": "0",
                    "maxvalue": str(item.get("marks", 0)),
                },
            )

    manifest = ET.Element(
        qname(manifest_namespace, "manifest"),
        {
            "identifier": f"{assessment_id}_manifest",
            qname(xsi_namespace, "schemaLocation"): (
                f"{manifest_namespace} http://www.imsglobal.org/xsd/imscp_v1p1.xsd"
            ),
        },
    )
    metadata = ET.SubElement(manifest, qname(manifest_namespace, "metadata"))
    ET.SubElement(metadata, qname(manifest_namespace, "schema")).text = "IMS Content"
    ET.SubElement(metadata, qname(manifest_namespace, "schemaversion")).text = "1.1.3"
    ET.SubElement(manifest, qname(manifest_namespace, "organizations"))
    resources = ET.SubElement(manifest, qname(manifest_namespace, "resources"))
    resource = ET.SubElement(
        resources,
        qname(manifest_namespace, "resource"),
        {
            "identifier": f"{assessment_id}_resource",
            "type": "imsqti_xmlv1p2",
            "href": "assessment.xml",
        },
    )
    ET.SubElement(
        resource,
        qname(manifest_namespace, "file"),
        {"href": "assessment.xml"},
    )

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as package:
        package.writestr(
            "imsmanifest.xml",
            ET.tostring(manifest, encoding="utf-8", xml_declaration=True),
        )
        package.writestr(
            "assessment.xml",
            ET.tostring(assessment_root, encoding="utf-8", xml_declaration=True),
        )
    buffer.seek(0)
    return buffer
