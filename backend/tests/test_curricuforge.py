import io
import json
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pytest
from docx import Document as DocxDocument

from app.main import create_app
from app.database.db import get_connection


SAMPLE_GROQ_CURRICULUM = {
    "course_overview": "A comprehensive graduate-level course in Distributed Cloud Systems and MLOps.",
    "course_objectives": [
        "Design fault-tolerant distributed microservices.",
        "Automate ML training and deployment pipelines.",
    ],
    "evaluation_strategy": "40% Labs & Projects, 30% Midterm, 30% Capstone.",
    "project_recommendations": ["Distributed Feature Store", "Kubernetes Inference Router"],
    "semesters": [
        {
            "semester_number": 1,
            "title": "Distributed Foundations",
            "summary": "Consensus, replication, and scalable messaging.",
            "total_hours": 40,
            "modules": [
                {
                    "title": "Consensus & Replication",
                    "description": "Raft, Paxos, and quorum systems.",
                    "suggested_hours": 20,
                    "topics": [
                        {
                            "unit_name": "Unit 1.1",
                            "title": "Raft Consensus Protocol",
                            "subtopics": ["Leader Election", "Log Replication", "Safety"],
                            "teaching_hours": 6,
                            "practical_activities": ["Implement Raft election simulator"],
                            "learning_resources": ["Designing Data-Intensive Applications"],
                        }
                    ],
                }
            ],
        }
    ],
    "learning_outcomes": [
        {
            "code": "CLO-1",
            "outcome_type": "CLO",
            "bloom_level": "Analyze",
            "category": "Knowledge-based",
            "statement": "Analyze trade-offs in CAP theorem and distributed consensus protocols.",
        },
        {
            "code": "PLO-1",
            "outcome_type": "PLO",
            "bloom_level": "Create",
            "category": "Application-based",
            "statement": "Architect resilient cloud-native platforms under production SLAs.",
        },
    ],
    "assessments": [
        {
            "assessment_type": "Multiple-Choice Question",
            "difficulty": "Intermediate",
            "title": "Consensus Safety Quiz",
            "prompt": "Which property guarantees at most one leader per term in Raft?",
            "options": ["A) Election Safety", "B) Log Matching", "C) Completeness", "D) Linearizability"],
            "answer_key": "A) Election Safety",
            "rubric": "100% for exact concept identification.",
        }
    ],
    "industry_alignment": {
        "technical_skills": ["Kubernetes", "gRPC", "Docker", "Prometheus"],
        "emerging_technologies": ["eBPF", "WebAssembly Cloud"],
        "industry_applications": ["High-throughput telemetry", "Real-time ML serving"],
        "recommended_tools": ["Go", "Terraform", "Grafana"],
        "career_opportunities": ["Distributed Systems Engineer", "MLOps Architect"],
        "skill_gap_analysis": "Academic programs often omit observability and chaos testing.",
        "suggested_improvements": ["Add OpenTelemetry tracing lab."],
    },
}


@pytest.fixture()
def app(tmp_path):
    db_path = str(tmp_path / "test.db")
    vec_dir = str(tmp_path / "vector_store")
    faiss_dir = str(tmp_path / "vector_store" / "faiss")
    upload_dir = str(tmp_path / "uploads")
    application = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": db_path,
            "VECTOR_STORE_DIR": vec_dir,
            "FAISS_INDEX_DIR": faiss_dir,
            "UPLOAD_FOLDER": upload_dir,
            "JWT_SECRET_KEY": "test-jwt-secret-curricuforge-32-bytes-minimum-key",
            "SECRET_KEY": "test-secret-curricuforge-32-bytes-minimum-key",
            "GROQ_API_KEY": "",
        }
    )
    return application


@pytest.fixture()
def client(app):
    return app.test_client()


def _register_and_login(client, email="prof@uni.edu", name="Dr. Ada"):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": "StrongPassword123!",
            "institution": "MIT",
        },
    )
    assert res.status_code == 201
    data = res.get_json()
    return data["token"], data["user"]


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["status"] == "ok"
    assert body["groq_configured"] is False


def test_auth_lifecycle_and_password_hashing(app, client):
    token, user = _register_and_login(client)
    assert user["email"] == "prof@uni.edu"

    # Verify password is not stored in plaintext
    conn = get_connection(app.config["DATABASE_PATH"])
    row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
    conn.close()
    assert row["password_hash"] != "StrongPassword123!"
    assert len(row["password_hash"]) > 20

    # Protected route works with token
    me_res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200

    # Logout revokes token
    out_res = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert out_res.status_code == 200

    me_after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401


def test_groq_missing_key_graceful_error(client):
    token, _ = _register_and_login(client)
    res = client.post(
        "/api/curricula/generate",
        headers={"Authorization": f"Bearer {token}"},
        json={"course_name": "Distributed Systems", "academic_discipline": "CS"},
    )
    assert res.status_code == 503
    assert "GROQ_API_KEY" in res.get_json()["error"]


def test_curriculum_generation_crud_versioning_isolation_and_export(app, client):
    app.config["GROQ_API_KEY"] = "test-key"
    token_a, _ = _register_and_login(client, email="alice@uni.edu", name="Alice")
    token_b, _ = _register_and_login(client, email="bob@uni.edu", name="Bob")
    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    with patch(
        "app.services.groq_service.GroqService.generate_curriculum",
        return_value=SAMPLE_GROQ_CURRICULUM,
    ):
        gen_res = client.post(
            "/api/curricula/generate",
            headers=headers_a,
            json={
                "course_name": "Distributed Cloud Systems",
                "academic_discipline": "Computer Science",
                "educational_level": "Postgraduate",
                "num_semesters": 1,
                "total_credits": 4,
                "use_rag": False,
            },
        )
    assert gen_res.status_code == 201
    curr = gen_res.get_json()["curriculum"]
    cid = curr["id"]
    assert curr["title"] == "Distributed Cloud Systems"
    assert len(curr["semesters"]) == 1
    assert len(curr["learning_outcomes"]) == 2
    assert len(curr["versions"]) == 1

    # User isolation check: Bob cannot access Alice's curriculum
    assert client.get(f"/api/curricula/{cid}", headers=headers_b).status_code == 404
    assert client.delete(f"/api/curricula/{cid}", headers=headers_b).status_code == 404

    # Edit & create v2 snapshot
    curr["status"] = "published"
    curr["title"] = "Distributed Cloud Systems v2"
    curr["create_version"] = True
    curr["version_note"] = "Published syllabus"
    upd_res = client.put(f"/api/curricula/{cid}", headers=headers_a, json=curr)
    assert upd_res.status_code == 200
    updated = upd_res.get_json()["curriculum"]
    assert updated["current_version"] == 2
    assert updated["status"] == "published"

    # Search & filter
    list_res = client.get("/api/curricula?status=published&search=Distributed", headers=headers_a)
    assert list_res.status_code == 200
    assert list_res.get_json()["total"] == 1

    # Duplicate
    dup_res = client.post(f"/api/curricula/{cid}/duplicate", headers=headers_a)
    assert dup_res.status_code == 201
    assert "(Copy)" in dup_res.get_json()["curriculum"]["title"]

    # Restore v1
    v1_id = [v["id"] for v in updated["versions"] if v["version_number"] == 1][0]
    rest_res = client.post(f"/api/curricula/{cid}/versions/{v1_id}/restore", headers=headers_a)
    assert rest_res.status_code == 200
    assert rest_res.get_json()["curriculum"]["title"] == "Distributed Cloud Systems"

    # Export PDF & DOCX
    pdf_res = client.get(f"/api/export/{cid}/pdf", headers=headers_a)
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF-")

    docx_res = client.get(f"/api/export/{cid}/docx", headers=headers_a)
    assert docx_res.status_code == 200
    doc = DocxDocument(io.BytesIO(docx_res.data))
    full_text = "\n".join(p.text for p in doc.paragraphs)
    assert "Distributed Cloud Systems" in full_text

    # Dashboard stats reflect records
    dash_res = client.get("/api/dashboard/stats", headers=headers_a)
    assert dash_res.status_code == 200
    assert dash_res.get_json()["stats"]["total_curricula"] == 2


def test_ai_outcomes_assessments_industry_and_chat(app, client):
    app.config["GROQ_API_KEY"] = "test-key"
    token, _ = _register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    with patch(
        "app.services.groq_service.GroqService.generate_curriculum",
        return_value=SAMPLE_GROQ_CURRICULUM,
    ):
        cid = client.post(
            "/api/curricula/generate",
            headers=headers,
            json={"course_name": "AI Engineering", "academic_discipline": "CS", "use_rag": False},
        ).get_json()["curriculum"]["id"]

    with patch(
        "app.services.groq_service.GroqService.generate_outcomes",
        return_value=[
            {
                "code": "CLO-1",
                "outcome_type": "CLO",
                "bloom_level": "Evaluate",
                "category": "Skill-based",
                "statement": "Evaluate LLM latency and accuracy trade-offs.",
            }
        ],
    ):
        res = client.post("/api/ai/generate-outcomes", headers=headers, json={"curriculum_id": cid})
        assert res.status_code == 200
        assert res.get_json()["learning_outcomes"][0]["bloom_level"] == "Evaluate"

    with patch(
        "app.services.groq_service.GroqService.generate_assessments",
        return_value=[
            {
                "assessment_type": "Capstone Project",
                "difficulty": "Advanced",
                "title": "RAG Pipeline",
                "prompt": "Build an end-to-end RAG evaluator.",
                "options": [],
                "answer_key": "Working repo + eval report",
                "rubric": "50% Recall, 50% Architecture",
            }
        ],
    ):
        res = client.post(
            "/api/ai/generate-assessments",
            headers=headers,
            json={"curriculum_id": cid, "difficulty": "Advanced", "assessment_type": "Capstone"},
        )
        assert res.status_code == 200
        assert res.get_json()["assessments"][0]["title"] == "RAG Pipeline"

    with patch(
        "app.services.groq_service.GroqService.generate_industry_alignment",
        return_value=SAMPLE_GROQ_CURRICULUM["industry_alignment"],
    ):
        res = client.post("/api/ai/industry-alignment", headers=headers, json={"curriculum_id": cid})
        assert res.status_code == 200
        assert res.get_json()["industry_alignment"]["is_ai_generated"] is True

    with patch(
        "app.services.groq_service.GroqService.summarize_session_title",
        return_value="Workload Optimization Chat",
    ), patch(
        "app.services.groq_service.GroqService.chat_with_assistant",
        return_value="Consider consolidating Module 2 theory into lab exercises.",
    ):
        chat_res = client.post(
            "/api/ai/chat",
            headers=headers,
            json={"curriculum_id": cid, "message": "Reduce course workload"},
        )
        assert chat_res.status_code == 200
        body = chat_res.get_json()
        assert len(body["messages"]) == 2
        sess_id = body["session_id"]

        sess_list = client.get("/api/ai/chat/sessions", headers=headers)
        assert sess_list.status_code == 200
        assert len(sess_list.get_json()["sessions"]) == 1

        del_sess = client.delete(f"/api/ai/chat/sessions/{sess_id}", headers=headers)
        assert del_sess.status_code == 200


def test_rag_upload_chroma_and_faiss_search(client):
    token, _ = _register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}

    # Reject disallowed extension
    bad_upload = client.post(
        "/api/knowledge/upload",
        headers=headers,
        data={"file": (io.BytesIO(b"exe"), "malware.exe")},
        content_type="multipart/form-data",
    )
    assert bad_upload.status_code == 400

    # Deterministic normalized embeddings so offline CI runs fast without HF Hub download
    def fake_embed(texts, model_name=None):
        vecs = []
        for t in texts:
            v = np.zeros(16, dtype="float32")
            for idx, ch in enumerate(t.encode("utf-8")):
                v[idx % 16] += (ch % 31) / 31.0
            norm = np.linalg.norm(v) or 1.0
            vecs.append(v / norm)
        return np.asarray(vecs, dtype="float32")

    sample_doc = b"Distributed Systems Syllabus: Raft consensus, Paxos, sharding, and vector clocks."
    with patch("app.services.rag_service.embed_texts", side_effect=fake_embed):
        up_res = client.post(
            "/api/knowledge/upload",
            headers=headers,
            data={
                "file": (io.BytesIO(sample_doc), "distributed_syllabus.txt"),
                "title": "Distributed Syllabus Standard",
                "subject": "Computer Science",
            },
            content_type="multipart/form-data",
        )
        assert up_res.status_code == 201
        doc_id = up_res.get_json()["document"]["id"]

        chroma_res = client.post(
            "/api/knowledge/search",
            headers=headers,
            json={"query": "Raft consensus", "engine": "chroma"},
        )
        assert chroma_res.status_code == 200
        assert len(chroma_res.get_json()["results"]) == 1
        assert chroma_res.get_json()["results"][0]["source_engine"] == "chromadb"

        faiss_res = client.post(
            "/api/knowledge/search",
            headers=headers,
            json={"query": "Raft consensus", "engine": "faiss"},
        )
        assert faiss_res.status_code == 200
        assert len(faiss_res.get_json()["results"]) == 1
        assert faiss_res.get_json()["results"][0]["source_engine"] == "faiss"

        del_res = client.delete(f"/api/knowledge/documents/{doc_id}", headers=headers)
        assert del_res.status_code == 200
