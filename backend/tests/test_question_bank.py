import json
import io
import xml.etree.ElementTree as ET
import zipfile
from unittest.mock import patch

import pytest
from pypdf import PdfReader

from app.main import create_app
from app.services.groq_service import GroqService


@pytest.fixture()
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(tmp_path / "test.db"),
        "VECTOR_STORE_DIR": str(tmp_path / "vector_store"),
        "FAISS_INDEX_DIR": str(tmp_path / "vector_store" / "faiss"),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "JWT_SECRET_KEY": "test-jwt-secret-curricuforge-32-bytes-minimum-key",
        "SECRET_KEY": "test-secret-curricuforge-32-bytes-minimum-key",
        "GROQ_API_KEY": "test-key",
    })
    return app.test_client()


def _create_curriculum(client):
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Question Author",
            "email": "questions@example.edu",
            "password": "StrongPassword123!",
            "institution": "Test University",
        },
    )
    assert response.status_code == 201
    headers = {"Authorization": f"Bearer {response.get_json()['token']}"}

    sample = {
        "course_overview": "A test course.",
        "course_objectives": [],
        "evaluation_strategy": "Semester examination",
        "project_recommendations": [],
        "semesters": [{
            "semester_number": 1,
            "title": "Core Concepts",
            "summary": "",
            "total_hours": 4,
            "modules": [{
                "title": "Chapter One",
                "description": "Core systems concepts",
                "suggested_hours": 4,
                "topics": [{
                    "title": "Distributed Systems",
                    "subtopics": ["Consensus"],
                    "teaching_hours": 4,
                    "practical_activities": ["Build a simulator"],
                    "learning_resources": [],
                }],
            }],
        }],
        "learning_outcomes": [{
            "code": "CLO-1",
            "outcome_type": "CLO",
            "bloom_level": "Apply",
            "category": "Skill-based",
            "statement": "Apply core systems concepts.",
        }],
        "assessments": [],
        "industry_alignment": {},
    }
    with patch(
        "app.services.groq_service.GroqService.generate_curriculum",
        return_value=sample,
    ):
        generated = client.post(
            "/api/curricula/generate",
            headers=headers,
            json={
                "course_name": "Test Systems",
                "academic_discipline": "Computer Science",
                "use_rag": False,
            },
        )
    assert generated.status_code == 201
    return headers, generated.get_json()["curriculum"]["id"]


def _question_bank(curriculum, semester, options=None):
    chapters = [module["title"] for module in semester["modules"]]
    return {
        "pattern": {
            "total_marks": 70,
            "short_question_count": 10,
            "short_marks_each": 2,
            "short_section_marks": 20,
            "long_bank_count": 20,
            "long_question_marks": 10,
            "long_attempt_count": 5,
            "long_section_marks": 50,
            "practical_question_count": 10,
            "practical_marks_each": 10,
            "chapters": chapters,
        },
        "short_questions": [
            {"number": i, "chapter": chapters[0], "question": f"Short question {i}", "marks": 2, "answer_outline": "Define the main concept."}
            for i in range(1, 21)
        ],
        "long_questions": [
            {"number": i, "chapter": chapters[0], "question": f"Long question {i}", "marks": 10, "answer_outline": "Explain with a justified example."}
            for i in range(1, 21)
        ],
        "practical_questions": [
            {"number": i, "chapter": chapters[0], "question": f"Practical question {i}", "marks": 10, "answer_outline": "Submit a working implementation.", "practical_type": "Lab"}
            for i in range(1, 11)
        ],
    }


def test_ai_question_bank_enforces_counts_marks_and_chapter_coverage(client):
    semester = {
        "semester_number": 1,
        "title": "Core Concepts",
        "modules": [
            {"title": f"Chapter {i}", "topics": [{"title": f"Topic {i}"}]}
            for i in range(1, 6)
        ],
    }
    responses = [
        json.dumps({"questions": [{"question": f"Short {i}", "answer_outline": "Key point", "difficulty": "Intermediate", "bloom_level": "Understand"} for i in range(20)]}),
        json.dumps({"questions": [{"question": f"Long {i}", "answer_outline": "Explain and justify", "difficulty": "Advanced", "bloom_level": "Analyze"} for i in range(20)]}),
        json.dumps({"questions": [{"question": f"Practical {i}", "answer_outline": "Working output", "difficulty": "Intermediate", "bloom_level": "Apply", "practical_type": "Lab"} for i in range(10)]}),
    ]
    with client.application.app_context(), patch.object(
        GroqService,
        "_call_chat",
        side_effect=responses,
    ):
        bank = GroqService().generate_question_bank(
            {"title": "Test Systems", "discipline": "Computer Science"},
            semester,
            {
                "difficulty_balance": "balanced",
                "bloom_focus": "analyze",
                "chapter_weights": {
                    "Chapter 1": 5,
                    "Chapter 2": 1,
                    "Chapter 3": 2,
                    "Chapter 4": 3,
                    "Chapter 5": 4,
                },
            },
        )

    assert len(bank["short_questions"]) == 20
    assert len(bank["long_questions"]) == 20
    assert len(bank["practical_questions"]) == 10
    assert {item["marks"] for item in bank["short_questions"]} == {2}
    assert {item["marks"] for item in bank["long_questions"]} == {10}
    assert set(bank["pattern"]["chapters"]) == {
        item["chapter"] for item in bank["long_questions"]
    }
    assert bank["pattern"]["total_marks"] == 70
    assert bank["pattern"]["chapter_weights"]["Chapter 1"] == 5
    assert bank["pattern"]["bloom_focus"] == "analyze"


def test_generates_persists_and_exports_semester_question_bank(client):
    headers, curriculum_id = _create_curriculum(client)
    with patch(
        "app.routes.question_bank_routes.GroqService.generate_question_bank",
        side_effect=_question_bank,
    ):
        generated = client.post(
            f"/api/curricula/{curriculum_id}/question-bank",
            headers=headers,
            json={"semester_number": 1},
        )

    assert generated.status_code == 201
    bank = generated.get_json()["question_bank"]
    assert len(bank["short_questions"]) == 20
    assert len(bank["long_questions"]) == 20
    assert len(bank["practical_questions"]) == 10
    assert {q["marks"] for q in bank["short_questions"]} == {2}
    assert {q["marks"] for q in bank["long_questions"]} == {10}

    edited = client.put(
        f"/api/curricula/{curriculum_id}/question-bank/questions/short_questions/1?semester_number=1",
        headers=headers,
        json={
            "question": "Edited short question",
            "answer_outline": "Edited marking point",
            "approved": True,
            "difficulty": "Advanced",
            "bloom_level": "Analyze",
        },
    )
    assert edited.status_code == 200
    assert edited.get_json()["question_bank"]["short_questions"][0]["approved"] is True

    reorder = client.put(
        f"/api/curricula/{curriculum_id}/question-bank/reorder",
        headers=headers,
        json={
            "semester_number": 1,
            "section": "short_questions",
            "order": list(range(2, 21)) + [1],
        },
    )
    assert reorder.status_code == 200
    assert reorder.get_json()["question_bank"]["short_questions"][-1]["question"] == "Edited short question"

    with patch(
        "app.routes.question_bank_routes.GroqService.regenerate_question",
        return_value={
            **reorder.get_json()["question_bank"]["short_questions"][-1],
            "question": "Regenerated individual question",
            "answer_outline": "New expected points",
            "approved": False,
        },
    ):
        regenerated = client.post(
            f"/api/curricula/{curriculum_id}/question-bank/questions/short_questions/20/regenerate?semester_number=1",
            headers=headers,
            json={},
        )
    assert regenerated.status_code == 200
    assert regenerated.get_json()["question_bank"]["short_questions"][-1]["approved"] is False

    template = client.post(
        "/api/question-bank/templates",
        headers=headers,
        json={
            "title": "Balanced Exam",
            "settings": {
                "difficulty_balance": "balanced",
                "bloom_focus": "balanced",
                "chapter_weights": {"Chapter One": 3},
            },
        },
    )
    assert template.status_code == 201
    templates = client.get("/api/question-bank/templates", headers=headers)
    assert templates.get_json()["templates"][0]["title"] == "Balanced Exam"

    papers_response = client.post(
        f"/api/curricula/{curriculum_id}/question-bank/papers",
        headers=headers,
        json={"semester_number": 1, "variants": 2},
    )
    assert papers_response.status_code == 201
    papers = papers_response.get_json()["papers"]
    assert len(papers) == 2
    assert papers[0]["total_marks"] == 70
    assert papers[0]["title"] != papers[1]["title"]

    custom_paper = client.post(
        f"/api/curricula/{curriculum_id}/question-bank/papers",
        headers=headers,
        json={
            "semester_number": 1,
            "variants": 1,
            "question_numbers": {
                "short": list(range(1, 11)),
                "long": list(range(1, 6)),
            },
        },
    )
    assert custom_paper.status_code == 201
    assert len(custom_paper.get_json()["papers"][0]["sections"][0]["questions"]) == 10
    assert client.post(
        f"/api/curricula/{curriculum_id}/question-bank/papers",
        headers=headers,
        json={
            "semester_number": 1,
            "variants": 1,
            "question_numbers": {
                "short": [1] * 10,
                "long": list(range(1, 6)),
            },
        },
    ).status_code == 400

    paper_pdf = client.get(
        f"/api/export/{curriculum_id}/exam-paper.pdf?paper_id={papers[0]['id']}",
        headers=headers,
    )
    key_pdf = client.get(
        f"/api/export/{curriculum_id}/answer-key.pdf?paper_id={papers[0]['id']}",
        headers=headers,
    )
    assert paper_pdf.status_code == 200 and paper_pdf.data.startswith(b"%PDF-")
    assert key_pdf.status_code == 200 and key_pdf.data.startswith(b"%PDF-")
    key_text = "\n".join(
        page.extract_text() or ""
        for page in PdfReader(io.BytesIO(key_pdf.data)).pages
    )
    assert "Instructor Answer Key" in key_text
    assert "Explain with a justified example" in key_text

    moodle_xml = client.get(
        f"/api/export/{curriculum_id}/question-bank.moodle.xml?semester_number=1",
        headers=headers,
    )
    assert moodle_xml.status_code == 200
    moodle_root = ET.fromstring(moodle_xml.data)
    assert len(moodle_root.findall("question")) == 50
    assert "answer_outline" not in moodle_xml.get_data(as_text=True)

    qti_response = client.get(
        f"/api/export/{curriculum_id}/question-bank.qti.zip?semester_number=1",
        headers=headers,
    )
    assert qti_response.status_code == 200
    assert qti_response.mimetype == "application/zip"
    with zipfile.ZipFile(io.BytesIO(qti_response.data)) as qti_package:
        assert set(qti_package.namelist()) == {"imsmanifest.xml", "assessment.xml"}
        manifest = ET.fromstring(qti_package.read("imsmanifest.xml"))
        assessment_bytes = qti_package.read("assessment.xml")
        assessment_xml = ET.fromstring(assessment_bytes)
    assert any(element.tag.endswith("resource") for element in manifest.iter())
    items = [
        element for element in assessment_xml.iter()
        if element.tag.endswith("}item")
    ]
    assert len(items) == 50
    point_values = [
        field.findtext(".//{*}fieldentry")
        for item in items
        for field in item.findall(".//{*}qtimetadatafield")
        if field.findtext("{*}fieldlabel") == "points_possible"
    ]
    assert point_values.count("2") == 20
    assert point_values.count("10") == 30
    assert "answer_outline" not in assessment_bytes.decode("utf-8")

    assert client.delete(
        f"/api/question-bank/templates/{template.get_json()['template']['id']}",
        headers=headers,
    ).status_code == 200

    stored = client.get(
        f"/api/curricula/{curriculum_id}/question-bank?semester_number=1",
        headers=headers,
    )
    assert stored.status_code == 200
    assert len(stored.get_json()["question_bank"]["long_questions"]) == 20

    pdf_response = client.get(
        f"/api/export/{curriculum_id}/question-bank.pdf?semester_number=1",
        headers=headers,
    )
    assert pdf_response.status_code == 200
    assert pdf_response.data.startswith(b"%PDF-")
    text = "\n".join(
        page.extract_text() or ""
        for page in PdfReader(io.BytesIO(pdf_response.data)).pages
    )
    assert "Question Bank" in text
    assert "Short question 20" in text
    assert "Practical question 10" in text
