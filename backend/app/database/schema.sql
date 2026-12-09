PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    institution TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    jti TEXT NOT NULL UNIQUE,
    revoked_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS curricula (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    discipline TEXT NOT NULL,
    educational_level TEXT NOT NULL,
    degree_program TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published')),
    current_version INTEGER NOT NULL DEFAULT 1,
    ai_model_used TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL UNIQUE,
    course_name TEXT NOT NULL,
    description TEXT DEFAULT '',
    objectives_json TEXT DEFAULT '[]',
    duration TEXT DEFAULT '',
    num_semesters INTEGER NOT NULL DEFAULT 1,
    weekly_teaching_hours INTEGER NOT NULL DEFAULT 4,
    total_credits INTEGER NOT NULL DEFAULT 4,
    prerequisites TEXT DEFAULT '',
    difficulty TEXT DEFAULT 'Intermediate',
    target_audience TEXT DEFAULT '',
    industry_domain TEXT DEFAULT '',
    required_technical_skills TEXT DEFAULT '',
    learning_methodology TEXT DEFAULT '',
    additional_instructions TEXT DEFAULT '',
    evaluation_strategy TEXT DEFAULT '',
    project_recommendations_json TEXT DEFAULT '[]',
    schedule_settings_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS semesters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    semester_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    summary TEXT DEFAULT '',
    total_hours INTEGER NOT NULL DEFAULT 0,
    schedule_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS modules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    semester_id INTEGER NOT NULL,
    module_order INTEGER NOT NULL DEFAULT 1,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    suggested_hours INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (semester_id) REFERENCES semesters(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    module_id INTEGER NOT NULL,
    topic_order INTEGER NOT NULL DEFAULT 1,
    unit_name TEXT DEFAULT '',
    title TEXT NOT NULL,
    subtopics_json TEXT DEFAULT '[]',
    teaching_hours INTEGER NOT NULL DEFAULT 2,
    practical_activities_json TEXT DEFAULT '[]',
    learning_resources_json TEXT DEFAULT '[]',
    FOREIGN KEY (module_id) REFERENCES modules(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_outcomes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    outcome_type TEXT NOT NULL DEFAULT 'CLO' CHECK (outcome_type IN ('CLO', 'PLO')),
    bloom_level TEXT NOT NULL DEFAULT 'Apply',
    category TEXT NOT NULL DEFAULT 'Knowledge-based',
    statement TEXT NOT NULL,
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    assessment_type TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT 'Intermediate',
    title TEXT NOT NULL,
    prompt TEXT NOT NULL,
    options_json TEXT DEFAULT '[]',
    answer_key TEXT DEFAULT '',
    rubric_json TEXT DEFAULT '{}',
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS curriculum_question_banks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    semester_number INTEGER NOT NULL,
    curriculum_version INTEGER NOT NULL DEFAULT 1,
    pattern_json TEXT NOT NULL,
    question_bank_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS curriculum_exam_papers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    semester_number INTEGER NOT NULL,
    question_bank_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    paper_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE,
    FOREIGN KEY (question_bank_id) REFERENCES curriculum_question_banks(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS instructor_question_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    settings_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, title),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS industry_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL UNIQUE,
    technical_skills_json TEXT DEFAULT '[]',
    emerging_technologies_json TEXT DEFAULT '[]',
    industry_applications_json TEXT DEFAULT '[]',
    recommended_tools_json TEXT DEFAULT '[]',
    career_opportunities_json TEXT DEFAULT '[]',
    skill_gap_analysis TEXT DEFAULT '',
    suggested_improvements_json TEXT DEFAULT '[]',
    is_ai_generated INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    curriculum_id INTEGER,
    title TEXT NOT NULL DEFAULT 'Curriculum Consultation',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS uploaded_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    subject TEXT DEFAULT '',
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL DEFAULT 0,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    chroma_collection TEXT DEFAULT '',
    faiss_indexed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    document_id INTEGER NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL DEFAULT '',
    filename TEXT NOT NULL DEFAULT '',
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES uploaded_documents(id) ON DELETE CASCADE,
    UNIQUE (document_id, chunk_index)
);

CREATE INDEX IF NOT EXISTS idx_knowledge_chunks_user
    ON knowledge_chunks(user_id);

CREATE TABLE IF NOT EXISTS curriculum_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    version_number INTEGER NOT NULL,
    change_summary TEXT DEFAULT '',
    snapshot_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS curriculum_rag_references (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    document_id INTEGER,
    filename TEXT NOT NULL,
    title TEXT DEFAULT '',
    source_engine TEXT NOT NULL,
    score REAL DEFAULT 0.0,
    excerpt TEXT DEFAULT '',
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE,
    FOREIGN KEY (document_id) REFERENCES uploaded_documents(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    action_type TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS curriculum_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    reviewer_name TEXT NOT NULL,
    reviewer_email TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','in_review','approved','changes_requested')),
    comment TEXT NOT NULL DEFAULT '',
    section TEXT NOT NULL DEFAULT 'General',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS curriculum_accreditation_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    curriculum_id INTEGER NOT NULL,
    framework TEXT NOT NULL,
    report_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (curriculum_id) REFERENCES curricula(id) ON DELETE CASCADE
);
