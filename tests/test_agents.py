"""End-to-end tests covering all 12 functional test cases across agents and Central Coordinator."""

from datetime import datetime, timedelta
import json

from agents.central_coordinator import CentralCoordinator
from database.db_connection import DatabaseManager
from database.seed_data import initialize_and_seed
from utils.pdf_parser import generate_sample_resume_pdf


def test_end_to_end_multi_agent_workflows(tmp_path):
    db_path = tmp_path / "e2e.db"
    db = initialize_and_seed(DatabaseManager(db_path))
    coordinator = CentralCoordinator(db)

    # 1. Create a student profile
    uid = db.execute(
        "INSERT INTO users (username, email, full_name) VALUES (?, ?, ?)",
        ("jordan_lee", "jordan@careersphere.edu", "Jordan Lee"),
    )
    ml_career = db.query_one("SELECT id, title FROM career_paths WHERE title = 'Machine Learning Engineer'")
    sid = db.execute(
        """
        INSERT INTO student_profiles (
            user_id, education_level, degree, gpa, interests,
            target_career_id, target_career_name, daily_study_hours
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid,
            "Undergraduate",
            "B.Tech Computer Science",
            8.6,
            json.dumps(["ai", "machine learning", "python"]),
            ml_career["id"],
            ml_career["title"],
            3.0,
        ),
    )

    # 2. Enter skills and choose career goal
    for sk, prof in [("Python", 4), ("SQL", 3), ("Statistics", 3)]:
        db.execute(
            "INSERT INTO skills (student_id, skill_name, category, proficiency) VALUES (?, ?, 'Technical', ?)",
            (sid, sk, prof),
        )

    # 3. Generate career recommendations
    career_res = coordinator.career_pilot.analyze_career_paths(sid)
    assert len(career_res["recommendations"]) >= 8
    assert career_res["target_analysis"]["title"] == "Machine Learning Engineer"
    assert len(career_res["missing_skill_names"]) > 0

    # 4 & 5. Generate & upload a sample PDF resume and extract information
    pdf_file = tmp_path / "jordan_resume.pdf"
    generate_sample_resume_pdf(
        output_path=pdf_file,
        full_name="Jordan Lee",
        skills="Python, Scikit-Learn, Pandas, SQL, PyTorch, Git",
    )
    parsed = coordinator.job_match.parse_and_store_resume(
        student_id=sid,
        filename="jordan_resume.pdf",
        pdf_source=pdf_file,
        sync_skills_to_profile=True,
    )
    assert "PyTorch" in parsed["entities"]["skills"]
    assert "Scikit-Learn" in parsed["entities"]["skills"]

    # 6 & 7. Compare resume with job descriptions & generate compatibility score
    matches = coordinator.job_match.match_against_jobs(sid, persist_results=True)
    assert len(matches) >= 8
    assert 0 <= matches[0]["overall_score"] <= 100
    assert matches[0]["explanation"]

    # 8. Recommend relevant books & test unavailable book alternatives
    books = coordinator.library_bot.recommend_books(
        sid, missing_skills=["Deep Learning", "Docker"]
    )
    assert len(books) >= 3
    # Borrow an available book and return it
    avail_book = next(b for b in books if b["is_available"])
    borrow_res = coordinator.library_bot.borrow_book(sid, avail_book["id"])
    assert borrow_res["success"] is True
    ret_res = coordinator.library_bot.return_book(borrow_res["borrow_id"])
    assert ret_res["success"] is True

    # 9 & 10. Add tasks with different deadlines & generate intelligent task schedule
    today = datetime.now().date()
    t1 = coordinator.task_genie.add_task(
        student_id=sid,
        title="Build Docker Inference Service",
        deadline=(today + timedelta(days=1)).isoformat(),
        category="Project",
        related_skill="Docker",
        priority_label="High",
        importance=5,
        estimated_hours=2.0,
    )
    coordinator.task_genie.add_task(
        student_id=sid,
        title="Read MLOps Primer",
        deadline=(today + timedelta(days=10)).isoformat(),
        category="Reading",
        related_skill="MLOps",
        priority_label="Low",
        importance=2,
        estimated_hours=1.5,
    )
    task_plan = coordinator.task_genie.prioritize_and_schedule(sid)
    assert task_plan["next_recommended_task"]["id"] == t1
    assert len(task_plan["weekly_schedule"]) >= 2

    # 11. Execute cross-agent integrated career development workflow
    plan = coordinator.run_integrated_career_workflow(
        sid, target_career_title="Machine Learning Engineer", create_tasks=True
    )
    assert plan["readiness_score"] > 0
    assert len(plan["roadmap_phases"]) == 3
    assert len(plan["book_recommendations"]) > 0
    assert len(plan["created_task_ids"]) > 0

    # Complete a task -> Step 6 adaptive update
    comp = coordinator.task_genie.complete_task(t1, boost_related_skill=True)
    assert comp["success"] is True
    sync = coordinator.sync_after_progress_update(sid, "Completed Docker task")
    assert sync["readiness_score"] > 0

    # Assistant multi-intent routing test
    qa = coordinator.handle_assistant_query(sid, "How can I improve my career readiness?")
    assert len(qa["agents_invoked"]) == 4

    # 12. Verify persistence after restarting coordinator with a fresh DB connection
    restarted_coordinator = CentralCoordinator(DatabaseManager(db_path))
    summary = restarted_coordinator.get_student_dashboard_summary(sid)
    assert summary["profile"]["full_name"] == "Jordan Lee"
    assert summary["tasks_completed"] >= 1
    logs = restarted_coordinator.db.query_all(
        "SELECT * FROM agent_activity_logs WHERE student_id = ?", (sid,)
    )
    assert len(logs) >= 5
