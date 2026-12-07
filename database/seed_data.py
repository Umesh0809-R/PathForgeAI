"""Database seeding script for CareerSphere AI."""

import csv
from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Optional

import config
from database.db_connection import DatabaseManager, get_db
from utils.auth import hash_password


def _split_semicolon(value: str) -> list[str]:
    return [item.strip() for item in (value or "").split(";") if item.strip()]


def seed_career_paths(db: DatabaseManager, csv_path: Optional[Path] = None) -> None:
    """Load career paths and their weighted skills from CSV."""
    path = csv_path or (config.DATA_DIR / "career_skills.csv")
    if not path.exists():
        return

    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        career_id_map: dict[str, int] = {}
        for row in reader:
            title = row["career_title"].strip()
            if title not in career_id_map:
                existing = db.query_one(
                    "SELECT id FROM career_paths WHERE title = ?", (title,)
                )
                if existing:
                    career_id = existing["id"]
                else:
                    career_id = db.execute(
                        """
                        INSERT INTO career_paths (
                            title, domain, description, min_education,
                            avg_salary_range, growth_outlook, difficulty_level,
                            recommended_certifications, interest_tags
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            title,
                            row["domain"].strip(),
                            row["description"].strip(),
                            row["min_education"].strip(),
                            row["avg_salary_range"].strip(),
                            row["growth_outlook"].strip(),
                            row["difficulty_level"].strip(),
                            json.dumps(_split_semicolon(row["certifications"])),
                            json.dumps(_split_semicolon(row["interest_tags"])),
                        ),
                    )
                career_id_map[title] = career_id

            career_id = career_id_map[title]
            skill_name = row["skill_name"].strip()
            exists_skill = db.query_one(
                "SELECT id FROM career_skills WHERE career_id = ? AND skill_name = ?",
                (career_id, skill_name),
            )
            if not exists_skill:
                db.execute(
                    """
                    INSERT INTO career_skills (
                        career_id, skill_name, importance_weight, required_proficiency, is_core
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        career_id,
                        skill_name,
                        float(row["importance_weight"]),
                        int(row["required_proficiency"]),
                        int(row["is_core"]),
                    ),
                )


def seed_jobs(db: DatabaseManager, csv_path: Optional[Path] = None) -> None:
    """Load sample job descriptions from CSV."""
    path = csv_path or (config.DATA_DIR / "sample_jobs.csv")
    if not path.exists():
        return

    existing_count = db.query_one("SELECT COUNT(*) AS cnt FROM job_descriptions")["cnt"]
    if existing_count > 0:
        return

    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            db.execute(
                """
                INSERT INTO job_descriptions (
                    title, company, location, job_type, min_experience_years,
                    required_education, salary_range, required_skills, preferred_skills,
                    description_text
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["title"].strip(),
                    row["company"].strip(),
                    row["location"].strip(),
                    row["job_type"].strip(),
                    float(row["min_experience_years"]),
                    row["required_education"].strip(),
                    row["salary_range"].strip(),
                    json.dumps(_split_semicolon(row["required_skills"])),
                    json.dumps(_split_semicolon(row["preferred_skills"])),
                    row["description_text"].strip(),
                ),
            )


def seed_books(db: DatabaseManager, csv_path: Optional[Path] = None) -> None:
    """Load library books and skill mappings from CSV."""
    path = csv_path or (config.DATA_DIR / "sample_books.csv")
    if not path.exists():
        return

    existing_count = db.query_one("SELECT COUNT(*) AS cnt FROM books")["cnt"]
    if existing_count > 0:
        return

    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            book_id = db.execute(
                """
                INSERT INTO books (
                    title, author, category, isbn, difficulty,
                    total_copies, available_copies, rating, publication_year, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    row["title"].strip(),
                    row["author"].strip(),
                    row["category"].strip(),
                    row["isbn"].strip(),
                    row["difficulty"].strip(),
                    int(row["total_copies"]),
                    int(row["available_copies"]),
                    float(row["rating"]),
                    int(row["publication_year"]),
                    row["description"].strip(),
                ),
            )
            for idx, skill in enumerate(_split_semicolon(row["skills"])):
                weight = max(0.6, round(1.0 - idx * 0.1, 2))
                db.execute(
                    """
                    INSERT OR IGNORE INTO book_skills (book_id, skill_name, relevance_weight)
                    VALUES (?, ?, ?)
                    """,
                    (book_id, skill, weight),
                )


def seed_sample_students(db: DatabaseManager) -> None:
    """Seed demo student accounts, skills, tasks, borrow records, and progress history."""
    existing_users = db.query_one("SELECT COUNT(*) AS cnt FROM users")["cnt"]
    if existing_users > 0:
        # Backfill password hashes on pre-existing demo rows if needed
        for uname, raw_pw in (("alex_rivera", "alex123"), ("priya_nair", "priya123")):
            row = db.query_one(
                "SELECT id, password_hash FROM users WHERE username = ?", (uname,)
            )
            if row and not row.get("password_hash"):
                db.execute(
                    "UPDATE users SET password_hash = ? WHERE id = ?",
                    (hash_password(raw_pw), row["id"]),
                )
        return

    ml_career = db.query_one(
        "SELECT id, title FROM career_paths WHERE title = 'Machine Learning Engineer'"
    )
    ds_career = db.query_one(
        "SELECT id, title FROM career_paths WHERE title = 'Data Scientist'"
    )

    today = datetime.now().date()

    # Student 1: Alex Rivera
    u1_id = db.execute(
        "INSERT INTO users (username, email, full_name, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        ("alex_rivera", "alex.rivera@careersphere.edu", "Alex Rivera", hash_password("alex123"), "student"),
    )
    s1_id = db.execute(
        """
        INSERT INTO student_profiles (
            user_id, education_level, degree, graduation_year, gpa,
            interests, target_career_id, target_career_name,
            experience_years, daily_study_hours, preferred_study_time, bio
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            u1_id,
            "Undergraduate",
            "B.Tech Artificial Intelligence & Data Science",
            2026,
            8.7,
            json.dumps(["ai", "machine learning", "python", "deep learning", "research"]),
            ml_career["id"] if ml_career else None,
            ml_career["title"] if ml_career else "Machine Learning Engineer",
            0.5,
            3.5,
            "Evening",
            "Final-year AI student building end-to-end ML models and multi-agent applications.",
        ),
    )

    alex_skills = [
        ("Python", "Technical", 4, "manual", 1),
        ("Scikit-Learn", "Technical", 3, "manual", 1),
        ("Pandas", "Technical", 4, "manual", 1),
        ("SQL", "Technical", 3, "manual", 1),
        ("Statistics", "Domain", 3, "manual", 1),
        ("Git", "Tool", 4, "manual", 1),
        ("Communication", "Soft", 4, "manual", 1),
    ]
    for name, cat, prof, src, ver in alex_skills:
        db.execute(
            """
            INSERT INTO skills (student_id, skill_name, category, proficiency, source, verified)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (s1_id, name, cat, prof, src, ver),
        )

    alex_tasks = [
        (
            "Complete PyTorch Autograd & Neural Net Lab",
            "Implement a 3-layer MLP and CNN on CIFAR-10 using PyTorch.",
            "Career",
            "PyTorch",
            "High",
            5,
            3.0,
            (today + timedelta(days=2)).isoformat(),
            "pending",
            "TaskGenie",
        ),
        (
            "Revise Linear Algebra Eigenvalues & SVD",
            "Review matrix decomposition notes for ML algorithms.",
            "Academic",
            "Linear Algebra",
            "High",
            4,
            2.0,
            (today + timedelta(days=1)).isoformat(),
            "pending",
            "CareerPilot",
        ),
        (
            "Containerize Iris Classifier API with Docker",
            "Create Dockerfile and test FastAPI inference endpoint locally.",
            "Project",
            "Docker",
            "Medium",
            4,
            2.5,
            (today + timedelta(days=5)).isoformat(),
            "pending",
            "CentralCoordinator",
        ),
        (
            "Submit Deep Learning Assignment 2",
            "Finish regularization and batch normalization experiments.",
            "Academic",
            "Deep Learning",
            "Critical",
            5,
            2.0,
            (today - timedelta(days=1)).isoformat(),
            "pending",
            "manual",
        ),
        (
            "Practice 15 SQL Window Function Queries",
            "Solve analytical SQL ranking and aggregation exercises.",
            "Career",
            "SQL",
            "Medium",
            3,
            1.5,
            (today - timedelta(days=3)).isoformat(),
            "completed",
            "manual",
        ),
        (
            "Build Scikit-Learn Titanic Baseline Pipeline",
            "Create ColumnTransformer and GridSearchCV baseline.",
            "Project",
            "Scikit-Learn",
            "High",
            4,
            2.5,
            (today - timedelta(days=5)).isoformat(),
            "completed",
            "CareerPilot",
        ),
    ]
    for title, desc, cat, skill, prio, imp, hrs, dl, status, src in alex_tasks:
        completed_at = datetime.now().isoformat(timespec="seconds") if status == "completed" else None
        db.execute(
            """
            INSERT INTO tasks (
                student_id, title, description, category, related_skill,
                priority_label, importance, estimated_hours, deadline,
                status, source_agent, completed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (s1_id, title, desc, cat, skill, prio, imp, hrs, dl, status, src, completed_at),
        )

    # Seed a borrow record for Alex
    first_book = db.query_one(
        "SELECT id FROM books WHERE available_copies > 0 ORDER BY id LIMIT 1"
    )
    if first_book:
        db.execute(
            """
            INSERT INTO borrow_records (student_id, book_id, due_date, status)
            VALUES (?, ?, ?, 'borrowed')
            """,
            (s1_id, first_book["id"], (today + timedelta(days=10)).isoformat()),
        )
        db.execute(
            "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
            (first_book["id"],),
        )

    # Seed historical progress snapshots for Alex so charts show real DB history
    history = [
        ((today - timedelta(days=21)).isoformat(), 38.0, 4, 52.0, 1, 5, 0, "Initial onboarding baseline"),
        ((today - timedelta(days=14)).isoformat(), 46.5, 5, 59.5, 2, 5, 1, "Completed Scikit-Learn baseline"),
        ((today - timedelta(days=7)).isoformat(), 54.0, 6, 65.0, 3, 4, 1, "Added SQL and Statistics practice"),
        (today.isoformat(), 61.5, 7, 68.5, 2, 4, 1, "Active ML Engineer preparation"),
    ]
    for rdate, rscore, scount, avg_match, tcomp, tpend, bbor, notes in history:
        db.execute(
            """
            INSERT INTO progress_records (
                student_id, recorded_date, readiness_score, skills_count,
                avg_job_match, tasks_completed, tasks_pending, books_borrowed, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (s1_id, rdate, rscore, scount, avg_match, tcomp, tpend, bbor, notes),
        )

    # Student 2: Priya Nair
    u2_id = db.execute(
        "INSERT INTO users (username, email, full_name, password_hash, role) VALUES (?, ?, ?, ?, ?)",
        ("priya_nair", "priya.nair@careersphere.edu", "Priya Nair", hash_password("priya123"), "student"),
    )
    s2_id = db.execute(
        """
        INSERT INTO student_profiles (
            user_id, education_level, degree, graduation_year, gpa,
            interests, target_career_id, target_career_name,
            experience_years, daily_study_hours, preferred_study_time, bio
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            u2_id,
            "Postgraduate",
            "M.Sc Data Analytics",
            2025,
            9.1,
            json.dumps(["data", "analytics", "statistics", "visualization"]),
            ds_career["id"] if ds_career else None,
            ds_career["title"] if ds_career else "Data Scientist",
            1.0,
            4.0,
            "Morning",
            "Graduate student specializing in statistical modeling, BI dashboards, and SQL.",
        ),
    )
    priya_skills = [
        ("Python", "Technical", 4, "manual", 1),
        ("SQL", "Technical", 5, "manual", 1),
        ("Statistics", "Domain", 4, "manual", 1),
        ("Pandas", "Technical", 4, "manual", 1),
        ("Data Visualization", "Technical", 4, "manual", 1),
        ("Communication", "Soft", 5, "manual", 1),
    ]
    for name, cat, prof, src, ver in priya_skills:
        db.execute(
            """
            INSERT INTO skills (student_id, skill_name, category, proficiency, source, verified)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (s2_id, name, cat, prof, src, ver),
        )
    db.execute(
        """
        INSERT INTO progress_records (
            student_id, recorded_date, readiness_score, skills_count,
            avg_job_match, tasks_completed, tasks_pending, books_borrowed, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (s2_id, today.isoformat(), 78.0, 6, 81.0, 4, 2, 0, "Strong analytics readiness"),
    )


def initialize_and_seed(db: Optional[DatabaseManager] = None) -> DatabaseManager:
    """Initialize schema and seed reference & demo data idempotently."""
    db_mgr = db or get_db()
    db_mgr.init_db()
    seed_career_paths(db_mgr)
    seed_jobs(db_mgr)
    seed_books(db_mgr)
    seed_sample_students(db_mgr)
    return db_mgr
