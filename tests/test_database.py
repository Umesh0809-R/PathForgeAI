"""Tests for SQLite schema, foreign keys, seeding, and persistence."""

import pytest

from database.db_connection import DatabaseManager
from database.seed_data import initialize_and_seed


EXPECTED_TABLES = {
    "users",
    "student_profiles",
    "skills",
    "career_paths",
    "career_skills",
    "resumes",
    "job_descriptions",
    "job_matches",
    "books",
    "book_skills",
    "borrow_records",
    "tasks",
    "learning_roadmaps",
    "progress_records",
    "agent_activity_logs",
    "user_feedback",
}


def test_schema_and_seed_idempotency(tmp_path):
    db_file = tmp_path / "test_careersphere.db"
    db = initialize_and_seed(DatabaseManager(db_file))

    rows = db.query_all("SELECT name FROM sqlite_master WHERE type = 'table'")
    table_names = {r["name"] for r in rows}
    assert EXPECTED_TABLES.issubset(table_names)

    careers_before = db.query_one("SELECT COUNT(*) AS cnt FROM career_paths")["cnt"]
    books_before = db.query_one("SELECT COUNT(*) AS cnt FROM books")["cnt"]
    jobs_before = db.query_one("SELECT COUNT(*) AS cnt FROM job_descriptions")["cnt"]

    assert careers_before >= 8
    assert books_before >= 18
    assert jobs_before >= 8

    # Re-running initialization must not duplicate seed records
    initialize_and_seed(DatabaseManager(db_file))
    assert db.query_one("SELECT COUNT(*) AS cnt FROM career_paths")["cnt"] == careers_before
    assert db.query_one("SELECT COUNT(*) AS cnt FROM books")["cnt"] == books_before
    assert db.query_one("SELECT COUNT(*) AS cnt FROM job_descriptions")["cnt"] == jobs_before


def test_persistence_across_reconnections(tmp_path):
    db_file = tmp_path / "persist.db"
    db1 = initialize_and_seed(DatabaseManager(db_file))
    uid = db1.execute(
        "INSERT INTO users (username, email, full_name) VALUES (?, ?, ?)",
        ("test_user", "test@edu.org", "Test Student"),
    )
    sid = db1.execute(
        "INSERT INTO student_profiles (user_id, degree) VALUES (?, ?)",
        (uid, "B.Tech AI"),
    )
    db1.execute(
        "INSERT INTO skills (student_id, skill_name, proficiency) VALUES (?, ?, ?)",
        (sid, "Python", 4),
    )

    # Simulate application restart with fresh DatabaseManager instance
    db2 = DatabaseManager(db_file)
    profile = db2.query_one("SELECT * FROM student_profiles WHERE id = ?", (sid,))
    skills = db2.query_all("SELECT * FROM skills WHERE student_id = ?", (sid,))
    assert profile is not None
    assert profile["degree"] == "B.Tech AI"
    assert len(skills) == 1
    assert skills[0]["skill_name"] == "Python"


def test_user_authentication_and_password_hashing(tmp_path):
    from utils.auth import authenticate_user

    db = initialize_and_seed(DatabaseManager(tmp_path / "auth.db"))
    ok = authenticate_user(db, "alex_rivera", "alex123")
    assert ok is not None
    assert ok["full_name"] == "Alex Rivera"

    ok_email = authenticate_user(db, "priya.nair@careersphere.edu", "priya123")
    assert ok_email is not None
    assert ok_email["username"] == "priya_nair"

    bad = authenticate_user(db, "alex_rivera", "wrongpassword")
    assert bad is None
