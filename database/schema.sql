-- CareerSphere AI SQLite Database Schema
-- Enables foreign key integrity for all relational tables.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    password_hash TEXT NOT NULL DEFAULT '',
    role TEXT NOT NULL DEFAULT 'student',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS student_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    education_level TEXT NOT NULL DEFAULT 'Undergraduate',
    degree TEXT NOT NULL DEFAULT 'B.Tech Computer Science',
    graduation_year INTEGER NOT NULL DEFAULT 2026,
    gpa REAL DEFAULT 8.0,
    interests TEXT NOT NULL DEFAULT '[]',           -- JSON list of interest tags
    target_career_id INTEGER,
    target_career_name TEXT DEFAULT '',
    experience_years REAL NOT NULL DEFAULT 0.0,
    daily_study_hours REAL NOT NULL DEFAULT 3.0,
    preferred_study_time TEXT NOT NULL DEFAULT 'Evening',
    bio TEXT DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (target_career_id) REFERENCES career_paths(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'Technical',      -- Technical, Soft, Tool, Domain
    proficiency INTEGER NOT NULL DEFAULT 3,          -- 1 (Beginner) to 5 (Expert)
    source TEXT NOT NULL DEFAULT 'manual',           -- manual, resume, task_completion
    verified INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (student_id, skill_name),
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS career_paths (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL UNIQUE,
    domain TEXT NOT NULL,
    description TEXT NOT NULL,
    min_education TEXT NOT NULL DEFAULT 'Undergraduate',
    avg_salary_range TEXT NOT NULL DEFAULT '$80,000 - $130,000',
    growth_outlook TEXT NOT NULL DEFAULT 'High',
    recommended_certifications TEXT NOT NULL DEFAULT '[]', -- JSON list
    interest_tags TEXT NOT NULL DEFAULT '[]',              -- JSON list
    difficulty_level TEXT NOT NULL DEFAULT 'Intermediate'
);

CREATE TABLE IF NOT EXISTS career_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    career_id INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    importance_weight REAL NOT NULL DEFAULT 1.0,     -- 0.1 to 1.0
    required_proficiency INTEGER NOT NULL DEFAULT 3, -- 1 to 5
    is_core INTEGER NOT NULL DEFAULT 1,
    UNIQUE (career_id, skill_name),
    FOREIGN KEY (career_id) REFERENCES career_paths(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    extracted_skills TEXT NOT NULL DEFAULT '[]',     -- JSON list
    extracted_education TEXT NOT NULL DEFAULT '[]',  -- JSON list
    extracted_experience TEXT NOT NULL DEFAULT '[]', -- JSON list
    extracted_projects TEXT NOT NULL DEFAULT '[]',   -- JSON list
    word_count INTEGER NOT NULL DEFAULT 0,
    uploaded_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS job_descriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT 'Remote',
    job_type TEXT NOT NULL DEFAULT 'Full-Time',
    min_experience_years REAL NOT NULL DEFAULT 0.0,
    required_education TEXT NOT NULL DEFAULT 'Bachelor',
    description_text TEXT NOT NULL,
    required_skills TEXT NOT NULL DEFAULT '[]',      -- JSON list
    preferred_skills TEXT NOT NULL DEFAULT '[]',     -- JSON list
    salary_range TEXT DEFAULT 'Competitive',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS job_matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    resume_id INTEGER,
    job_id INTEGER NOT NULL,
    overall_score REAL NOT NULL,
    tfidf_score REAL NOT NULL,
    skill_coverage_score REAL NOT NULL,
    matched_skills TEXT NOT NULL DEFAULT '[]',       -- JSON list
    missing_skills TEXT NOT NULL DEFAULT '[]',       -- JSON list
    match_verdict TEXT NOT NULL,
    explanation TEXT NOT NULL,
    analyzed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL,
    FOREIGN KEY (job_id) REFERENCES job_descriptions(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    category TEXT NOT NULL,
    isbn TEXT UNIQUE,
    description TEXT NOT NULL,
    difficulty TEXT NOT NULL DEFAULT 'Intermediate',
    total_copies INTEGER NOT NULL DEFAULT 3,
    available_copies INTEGER NOT NULL DEFAULT 3,
    rating REAL NOT NULL DEFAULT 4.5,
    publication_year INTEGER DEFAULT 2023
);

CREATE TABLE IF NOT EXISTS book_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL,
    skill_name TEXT NOT NULL,
    relevance_weight REAL NOT NULL DEFAULT 1.0,
    UNIQUE (book_id, skill_name),
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS borrow_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    borrowed_at TEXT NOT NULL DEFAULT (datetime('now')),
    due_date TEXT NOT NULL,
    returned_at TEXT,
    status TEXT NOT NULL DEFAULT 'borrowed',         -- borrowed, returned
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    category TEXT NOT NULL DEFAULT 'Career',         -- Career, Academic, Project, Reading, Interview
    related_skill TEXT DEFAULT '',
    priority_label TEXT NOT NULL DEFAULT 'Medium',   -- Low, Medium, High, Critical
    importance INTEGER NOT NULL DEFAULT 3,           -- 1 to 5
    estimated_hours REAL NOT NULL DEFAULT 2.0,
    deadline TEXT NOT NULL,                          -- YYYY-MM-DD
    status TEXT NOT NULL DEFAULT 'pending',          -- pending, in_progress, completed
    utility_score REAL NOT NULL DEFAULT 0.0,
    scheduled_date TEXT DEFAULT '',
    scheduled_slot TEXT DEFAULT '',
    source_agent TEXT NOT NULL DEFAULT 'manual',     -- manual, TaskGenie, CentralCoordinator
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_roadmaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    career_id INTEGER NOT NULL,
    phase_number INTEGER NOT NULL,
    phase_title TEXT NOT NULL,
    target_skills TEXT NOT NULL DEFAULT '[]',        -- JSON list
    recommended_resources TEXT NOT NULL DEFAULT '[]',-- JSON list
    estimated_weeks INTEGER NOT NULL DEFAULT 2,
    status TEXT NOT NULL DEFAULT 'pending',          -- pending, in_progress, completed
    completion_pct REAL NOT NULL DEFAULT 0.0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE,
    FOREIGN KEY (career_id) REFERENCES career_paths(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS progress_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    recorded_date TEXT NOT NULL DEFAULT (date('now')),
    readiness_score REAL NOT NULL DEFAULT 0.0,
    skills_count INTEGER NOT NULL DEFAULT 0,
    avg_job_match REAL NOT NULL DEFAULT 0.0,
    tasks_completed INTEGER NOT NULL DEFAULT 0,
    tasks_pending INTEGER NOT NULL DEFAULT 0,
    books_borrowed INTEGER NOT NULL DEFAULT 0,
    notes TEXT DEFAULT '',
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    agent_name TEXT NOT NULL,
    input_received TEXT NOT NULL,
    analysis_performed TEXT NOT NULL,
    decision_made TEXT NOT NULL,
    recommended_action TEXT NOT NULL,
    confidence_score REAL DEFAULT 1.0,
    execution_ms REAL DEFAULT 0.0,
    metadata TEXT DEFAULT '{}',                      -- JSON details
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS user_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    agent_name TEXT NOT NULL,
    target_type TEXT NOT NULL,                       -- career, job, book, task, assistant
    target_id TEXT DEFAULT '',
    target_label TEXT DEFAULT '',
    rating INTEGER NOT NULL,                         -- 1 (negative/thumbs down) to 5 (positive/thumbs up)
    helpful INTEGER NOT NULL DEFAULT 1,              -- 1 or 0
    comment TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (student_id) REFERENCES student_profiles(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_skills_student ON skills(student_id);
CREATE INDEX IF NOT EXISTS idx_tasks_student_status ON tasks(student_id, status);
CREATE INDEX IF NOT EXISTS idx_logs_agent_time ON agent_activity_logs(agent_name, created_at);
CREATE INDEX IF NOT EXISTS idx_feedback_student_agent ON user_feedback(student_id, agent_name);
CREATE INDEX IF NOT EXISTS idx_job_matches_student ON job_matches(student_id);
CREATE INDEX IF NOT EXISTS idx_borrow_student ON borrow_records(student_id, status);
