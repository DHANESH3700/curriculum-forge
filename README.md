# CurricuForge — Generative AI-Powered Curriculum Design System

CurricuForge is a full-stack SaaS platform that helps educators, instructional designers, and academic departments design, manage, refine, and export structured, industry-aligned academic curricula using **Groq Cloud**, **ChromaDB**, **FAISS**, and **Hugging Face sentence-transformers**.

---

## Core Capabilities

- **AI Curriculum Generator (15-Parameter Engine):** Generates complete, structured JSON curricula with course overviews, objectives, semester schedules, modules, units, topics, subtopics, teaching hours, lab activities, and learning resources.
- **Calendar-Aware Timetable:** Converts semester duration and weekly teaching hours into dated class sessions, skips Sundays and regional public holidays, advances missed sessions, and preserves planned teaching hours.
- **PVPSIT Course Catalog:** Uses the institute's published B.Tech and postgraduate program list to populate the generator, and validates selections on the server. The checked-in catalog includes its source and check date; update it when PVPSIT publishes new offerings.
- **Bloom's Taxonomy Learning Outcomes:** Produces measurable CLOs and PLOs categorized across Knowledge-based, Skill-based, and Application-based domains.
- **Industry Alignment Engine:** Synthesizes technical skills, emerging technologies, recommended tools, career paths, and skill-gap analysis—explicitly distinguishing AI advisory recommendations from verified institutional standards.
- **Semester Exam Question Bank:** Generates 20 two-mark short answers, 20 ten-mark long answers, and 10 practical questions per semester, balanced across chapters with difficulty and Bloom-level controls. Instructors can edit, review, reorder, and regenerate questions, build up to three balanced 70-mark exam versions, export separate answer keys, save generation templates, and export Moodle XML or Canvas-compatible QTI 1.2 ZIP packages.
- **Dual-Vector RAG Knowledge Base:** Upload PDF, DOCX, TXT, or Markdown reference documents; extract and chunk text; generate Hugging Face embeddings (`sentence-transformers/all-MiniLM-L6-v2` by default); index into both **ChromaDB** and **FAISS**; and ground Groq generation with retrieved citations.
- **AI Curriculum Assistant:** Context-aware chat supporting curriculum refinement, workload optimization, project ideation, outcome explanation, and two-curriculum comparisons.
- **Curriculum Management & Versioning:** Save, edit, search, filter by status, duplicate, snapshot versions, and restore historical versions with strict user-level isolation.
- **Academic PDF & DOCX Export:** Export formatted syllabi with course metadata, outcomes, semester tables, assessments, and industry alignment.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React.js, Vite, Tailwind CSS, JavaScript, HTML5, CSS3, Lucide Icons |
| **Backend** | Python 3, Flask, Gunicorn |
| **Database** | SQLite3 (16 normalized relational tables with foreign key enforcement) |
| **Generative AI** | Groq Cloud API (`openai/gpt-oss-120b` primary, `openai/gpt-oss-20b` fast tasks) |
| **Vector Stores** | ChromaDB + FAISS (`IndexFlatIP` cosine similarity) |
| **Embeddings** | Hugging Face `sentence-transformers` (`all-MiniLM-L6-v2`, configurable) |
| **Calendar & Exports** | Python `holidays` calendars, ReportLab (PDF), python-docx (DOCX), pypdf (PDF extraction) |
| **Deployment** | Vercel (Frontend), Gunicorn on Python hosting (Backend) |

---

## System Architecture

```mermaid
flowchart LR
    UI["React + Tailwind + Vite\n(Vercel)"] -->|HTTPS REST + JWT| API["Flask + Gunicorn\n(Python Backend)"]
    API --> DB[("SQLite3\n16 Tables")]
    API -->|Curriculum / Chat / Outcomes| GROQ["Groq Cloud API\n(Primary + Fast Models)"]
    API -->|Upload & Chunk| HF["Hugging Face\nsentence-transformers"]
    HF --> CHROMA[("ChromaDB\nPersistent Vector Store")]
    HF --> FAISS[("FAISS\nIndexFlatIP + Metadata")]
    API -->|ReportLab / python-docx| EXPORT["PDF & DOCX Exports"]
```

---

## Project Structure

```text
curriculum/
├── frontend/
│   ├── src/
│   │   ├── components/         # ProtectedRoute, Modal, Badge, EmptyState, LoadingSpinner
│   │   ├── context/            # AuthContext, ToastContext
│   │   ├── layouts/            # AppLayout (responsive dark SaaS sidebar & mobile drawer)
│   │   ├── pages/              # Landing, Login, Register, Dashboard, Generator, Library, Detail, Assistant, KnowledgeBase
│   │   ├── services/           # api.js (JWT fetch wrapper & blob downloader)
│   │   ├── test/               # Vitest + React Testing Library specs
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── tailwind.config.js
│   ├── vite.config.js
│   ├── vercel.json
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── database/           # schema.sql, db.py, init_db.py
│   │   ├── models/             # user_model.py, curriculum_model.py
│   │   ├── routes/             # auth, dashboard, curriculum, ai, knowledge, export
│   │   ├── services/           # groq_service.py, curriculum_normalizer.py, rag_service.py, export_service.py
│   │   ├── utils/              # security.py (JWT, hashing, upload path guards), validators.py
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/                  # Pytest integration & unit suite
│   ├── vector_store/           # ChromaDB & FAISS persistent storage
│   ├── uploads/                # Uploaded reference documents
│   ├── gunicorn.conf.py
│   ├── wsgi.py
│   ├── Procfile
│   ├── requirements.txt
│   └── .env.example
├── .gitignore
└── README.md
```

---

## Local Installation & Setup

### 1. Backend Setup (Flask + SQLite + RAG)

From the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and set your secrets:
- `GROQ_API_KEY` (required for AI generation and assistant endpoints)
- `SECRET_KEY` and `JWT_SECRET_KEY` (strong random strings)

Initialize SQLite and start the backend:

```powershell
python -m app.database.init_db
python -m app.main
```

The backend runs on `http://localhost:5000` (health check: `GET /api/health`).

### 2. Frontend Setup (React + Vite + Tailwind)

In a separate terminal from the repository root:

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

The frontend runs on `http://localhost:5173` and proxies `/api` requests to `http://127.0.0.1:5000`.

### Academic Timetable Inputs

When generating a curriculum, set the semester duration in weeks, the first semester start date, weekly teaching hours, classes per week, class days, and class start time. Select a holiday calendar using an ISO region code, such as `IN` (India), `IN-MH` (Maharashtra), or `US-CA` (California). Sundays and matching public holidays are not scheduled; the timetable moves those sessions to the next selected class day, so the end date may extend to preserve all teaching hours. Subsequent semesters start after the previous semester's final scheduled class.

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `FLASK_ENV` | `development` | Environment mode (`development` or `production`) |
| `PORT` | `5000` | HTTP server port |
| `SECRET_KEY` | — | Flask application secret key |
| `JWT_SECRET_KEY` | — | HMAC-SHA256 signing key for JWT tokens |
| `JWT_EXPIRATION_HOURS` | `24` | Token lifetime in hours |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins (comma-separated) |
| `DATABASE_PATH` | `./database/curricuforge.db` | SQLite database file path |
| `GROQ_API_KEY` | — | Groq Cloud API key (backend-only, never exposed to client) |
| `GROQ_PRIMARY_MODEL` | `openai/gpt-oss-120b` | Primary model for curriculum, outcomes, assessments, alignment, chat |
| `GROQ_FAST_MODEL` | `openai/gpt-oss-20b` | Faster model for lightweight tasks such as chat session titles |
| `GROQ_MAX_TOKENS` | `8192` | Maximum generation tokens |
| `GROQ_TEMPERATURE` | `0.4` | Sampling temperature |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Hugging Face embedding model |
| `VECTOR_STORE_DIR` | `./vector_store` | ChromaDB persistence directory |
| `FAISS_INDEX_DIR` | `./vector_store/faiss` | FAISS index and metadata directory |
| `UPLOAD_FOLDER` | `./uploads` | Reference document upload directory |
| `MAX_CONTENT_LENGTH_MB` | `10` | Maximum upload file size in MB |

### Frontend (`frontend/.env`)

| Variable | Default | Description |
| --- | --- | --- |
| `VITE_API_BASE_URL` | `http://localhost:5000/api` | Backend REST API base URL (omit or use `/api` for Vite dev proxy) |

---

## API Reference

### Authentication
- `POST /api/auth/register` — Register educator account and issue JWT
- `POST /api/auth/login` — Authenticate and issue JWT
- `POST /api/auth/logout` — Revoke current JWT (`Authorization: Bearer <token>`)
- `GET /api/auth/me` — Fetch authenticated educator profile

### Dashboard & Curricula
- `GET /api/dashboard/stats` — Workspace counts, recent curricula, and activity log
- `POST /api/curricula/generate` — Generate, normalize, and store curriculum via Groq + optional RAG
- `GET /api/curricula?search=&discipline=&status=` — List and filter user's curricula
- `GET /api/curricula/:id` — Retrieve full curriculum details
- `PUT /api/curricula/:id` — Update curriculum and optionally create a version snapshot
- `DELETE /api/curricula/:id` — Delete curriculum
- `POST /api/curricula/:id/duplicate` — Clone curriculum
- `GET /api/curricula/:id/versions` — List saved versions
- `POST /api/curricula/:id/versions/:versionId/restore` — Restore a saved version

### AI Modules
- `GET /api/curricula/catalog` — List PVPSIT programs with official source metadata for curriculum generation
- `POST /api/ai/generate-outcomes` — Regenerate Bloom's Taxonomy CLOs/PLOs
- `GET /api/curricula/:id/question-bank?semester_number=` — Retrieve the latest saved semester question bank
- `POST /api/curricula/:id/question-bank` — Generate and save the chapter-balanced question bank
- `PUT /api/curricula/:id/question-bank/questions/:section/:number` — Edit or review a question
- `POST /api/curricula/:id/question-bank/questions/:section/:number/regenerate` — Regenerate one selected question
- `PUT /api/curricula/:id/question-bank/reorder` — Reorder questions within a section
- `GET /api/curricula/:id/question-bank/papers` / `POST /api/curricula/:id/question-bank/papers` — Build and retrieve balanced or custom exam versions
- `GET /api/question-bank/templates` / `POST /api/question-bank/templates` / `DELETE /api/question-bank/templates/:id` — Manage instructor templates
- `POST /api/ai/industry-alignment` — Generate industry skills and gap analysis
- `POST /api/ai/chat` — Context-aware AI Curriculum Assistant (supports two-curriculum comparison)
- `GET /api/ai/chat/sessions` / `GET /api/ai/chat/sessions/:id` / `DELETE /api/ai/chat/sessions/:id`

### Knowledge Base (RAG) & Export
- `POST /api/knowledge/upload` — Upload PDF/DOCX/TXT/MD, chunk, embed, and index in ChromaDB & FAISS
- `GET /api/knowledge/documents` — List indexed documents
- `DELETE /api/knowledge/documents/:id` — Delete document from disk, SQLite, ChromaDB, and FAISS
- `POST /api/knowledge/search` — Query ChromaDB, FAISS, or both
- `GET /api/export/:id/pdf` — Download formatted PDF syllabus
- `GET /api/export/:id/docx` — Download formatted DOCX syllabus
- `GET /api/export/:id/question-bank.pdf?semester_number=` — Download printable semester exam and practical questions
- `GET /api/export/:id/exam-paper.pdf?paper_id=` — Download a generated exam paper
- `GET /api/export/:id/answer-key.pdf?paper_id=` — Download its separate instructor answer key
- `GET /api/export/:id/question-bank.moodle.xml?semester_number=` — Export questions for Moodle import
- `GET /api/export/:id/question-bank.qti.zip?semester_number=` — Export a Canvas-compatible QTI 1.2 ZIP package

---

The PVPSIT course catalog is based on the [official curriculum and syllabus page](https://www.pvpsiddhartha.ac.in/curriculumsyllabus_n.html).

## Testing

```powershell
# Backend test suite
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend test suite & production build
cd frontend
npm test
npm run build
```

---

## Deployment Guide

### Frontend on Vercel
1. Connect the GitHub repository to **Vercel** and set the **Root Directory** to `frontend`.
2. Build Command: `npm run build` | Output Directory: `dist`.
3. Set environment variable `VITE_API_BASE_URL=https://your-backend-domain.com/api`.
4. `frontend/vercel.json` handles SPA client-side routing rewrites automatically.

### Backend with Gunicorn (Linux Python Hosting)
1. Connect the GitHub repository to Render and deploy the root `render.yaml` Blueprint. It configures the Flask backend with Gunicorn; this project is WSGI, not FastAPI, so it does not use Uvicorn workers.
2. Set `GROQ_API_KEY` and `CORS_ORIGINS` in the Render service environment. Set `CORS_ORIGINS` to the exact Vercel frontend URL after deploying the frontend.
3. In Vercel, set `VITE_API_BASE_URL` to `https://your-render-service.onrender.com/api`, then redeploy the frontend.
4. Verify the backend at `https://your-render-service.onrender.com/api/health`.

The provided Render Blueprint uses the **Free** plan as requested. Free services can spin down when idle, and their local files are lost on spin-down or redeploy. Consequently, SQLite data, uploaded documents, and local vector indexes are not durable on this plan. Use paid hosting with a persistent disk (or migrate storage) before relying on the public app for persistent user data.

For another Linux Python host, use Python 3.11+ and this start command (configured in `backend/Procfile` and `backend/gunicorn.conf.py`):
   ```bash
   gunicorn --config gunicorn.conf.py wsgi:app
   ```

---

## Screenshots

- **Dark SaaS Dashboard:** KPI cards, recent curricula, activity stream, and quick generation shortcuts.
- **15-Field AI Curriculum Generator:** Interactive academic specification builder with ChromaDB/FAISS RAG grounding.
- **Curriculum Workspace:** Multi-tab editor for semester modules, Bloom's Taxonomy outcomes, industry alignment, assessments, version snapshots, and PDF/DOCX exports.

---

## Future Enhancements

- Multi-language curriculum translation and localization.
- Native LTI launch-based publishing and LMS assignment synchronization.

---

## Advanced Curriculum Studio

- CLO/PLO coverage matrix with module and assessment mapping.
- ABET, NAAC, QAA, and custom accreditation readiness reports.
- Automated structural quality checks and health scoring.
- Faculty review assignments, comments, and approval states.
- Applyable AI proposals with version snapshots.
- Calendar (`.ics`) and Canvas module CSV exports.
- Subject-filtered knowledge-base retrieval and source citations.
