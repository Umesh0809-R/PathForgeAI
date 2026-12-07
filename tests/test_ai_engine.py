"""Tests for local NLP, ML, Recommendation, Matching, Decision, and Feedback engines."""

from datetime import datetime, timedelta

from ai_engine.decision_engine import TaskDecisionEngine
from ai_engine.feedback_engine import FeedbackEngine
from ai_engine.intent_classifier import IntentClassifier
from ai_engine.matching_engine import JobMatchingEngine
from ai_engine.skill_extractor import SkillExtractor
from database.db_connection import DatabaseManager
from database.seed_data import initialize_and_seed


def test_skill_extractor_and_resume_entities():
    ext = SkillExtractor()
    sample_text = """
    EDUCATION
    B.Tech Computer Science, GPA 8.8, 2026
    SKILLS
    Python, sklearn, PyTorch, PostgreSQL, Docker, CI/CD, Git
    EXPERIENCE
    ML Intern at TechCorp (2025) - Built predictive pipelines
    PROJECTS
    Built an intelligent NLP chatbot using transformers
    """
    entities = ext.extract_resume_entities(sample_text)
    assert "Python" in entities["skills"]
    assert "Scikit-Learn" in entities["skills"]
    assert "SQL" in entities["skills"]
    assert "Docker" in entities["skills"]
    assert "CI/CD" in entities["skills"]
    assert len(entities["education"]) >= 1
    assert len(entities["experience"]) >= 1
    assert len(entities["projects"]) >= 1


def test_intent_classifier_all_core_queries():
    clf = IntentClassifier()
    cases = [
        ("What career suits my current skills?", "career_guidance"),
        ("What skills am I missing for a Data Scientist role?", "skill_gap"),
        ("Recommend books for learning Deep Learning.", "book_recommendation"),
        ("Analyse my resume against this job description.", "job_matching"),
        ("Create a weekly learning schedule.", "task_scheduling"),
        ("Which task should I complete first?", "task_scheduling"),
        ("How can I improve my career readiness?", "integrated_plan"),
    ]
    for query, expected_intent in cases:
        res = clf.classify(query)
        assert res["intent"] == expected_intent, f"Query '{query}' got {res['intent']}"
        assert res["confidence"] > 0.35

    gap_res = clf.classify("What skills am I missing for a Data Scientist role?")
    assert gap_res["entities"]["career"] == "Data Scientist"


def test_job_matching_engine_explainable_scores():
    engine = JobMatchingEngine()
    job = {
        "id": 1,
        "title": "Junior ML Engineer",
        "company": "TestLab",
        "min_experience_years": 0.5,
        "required_education": "Bachelor",
        "required_skills": '["Python", "Machine Learning", "Scikit-Learn", "SQL"]',
        "preferred_skills": '["PyTorch", "Docker"]',
        "description_text": "Build machine learning models in Python with Scikit-Learn and SQL.",
    }
    strong = engine.match(
        candidate_text="Built machine learning pipelines in Python Scikit-Learn SQL PyTorch Docker",
        candidate_skills=["Python", "Machine Learning", "Scikit-Learn", "SQL", "PyTorch"],
        candidate_education="Undergraduate B.Tech",
        candidate_experience_years=1.0,
        job=job,
    )
    weak = engine.match(
        candidate_text="Graphic design and basic spreadsheets",
        candidate_skills=["Communication"],
        candidate_education="Undergraduate",
        candidate_experience_years=0.0,
        job=job,
    )
    assert strong["overall_score"] > weak["overall_score"] + 30.0
    assert strong["skill_coverage_score"] == 100.0
    assert "Python" in strong["matched_skills"]
    assert "Python" in weak["missing_skills"]


def test_task_decision_engine_utility_and_scheduling():
    engine = TaskDecisionEngine()
    today = datetime.now().date()
    tasks = [
        {
            "id": 1,
            "title": "Overdue ML Lab",
            "category": "Academic",
            "related_skill": "PyTorch",
            "priority_label": "Critical",
            "importance": 5,
            "estimated_hours": 2.0,
            "deadline": (today - timedelta(days=1)).isoformat(),
            "status": "pending",
        },
        {
            "id": 2,
            "title": "Long-Term Optional Reading",
            "category": "Reading",
            "related_skill": "Git",
            "priority_label": "Low",
            "importance": 2,
            "estimated_hours": 2.0,
            "deadline": (today + timedelta(days=14)).isoformat(),
            "status": "pending",
        },
    ]
    ranked = engine.rank_tasks(tasks, target_career_skills=["PyTorch", "Docker"])
    assert ranked[0]["id"] == 1
    assert ranked[0]["is_overdue"] is True
    assert ranked[0]["utility_score"] > ranked[1]["utility_score"]

    schedule, adjustments = engine.generate_weekly_schedule(ranked, daily_study_hours=3.0)
    assert len(schedule) >= 2
    assert any("overdue" in a.lower() for a in adjustments)


def test_feedback_engine_updates_adjustments(tmp_path):
    db = initialize_and_seed(DatabaseManager(tmp_path / "fb.db"))
    fb = FeedbackEngine(db)
    fb.record_feedback(
        student_id=1,
        agent_name="CareerPilot",
        target_type="career",
        target_label="Data Scientist",
        helpful=True,
        rating=5,
    )
    fb.record_feedback(
        student_id=1,
        agent_name="CareerPilot",
        target_type="career",
        target_label="Cybersecurity Analyst",
        helpful=False,
        rating=1,
    )
    adj = fb.get_adjustments(1, "CareerPilot", "career")
    assert adj["Data Scientist"] > 0
    assert adj["Cybersecurity Analyst"] < 0
