"""Smoke tests verifying all 12 Streamlit page renderers execute without errors."""

from agents.central_coordinator import CentralCoordinator
from app import PAGES
from database.db_connection import DatabaseManager
from database.seed_data import initialize_and_seed
from modules.analytics import render_progress_analytics
from modules.assistant import render_central_assistant
from modules.auth_ui import render_login_portal
from modules.career import render_career_guidance
from modules.dashboard import render_dashboard
from modules.jobs import render_job_matching
from modules.library import render_smart_library
from modules.monitor import render_agent_monitor
from modules.profile_settings import render_settings, render_user_profile
from modules.resume import render_resume_analyzer
from modules.roadmap import render_career_roadmap
from modules.tasks import render_task_planner


def test_all_12_ui_pages_execute_cleanly(tmp_path):
    db = initialize_and_seed(DatabaseManager(tmp_path / "ui_test.db"))
    coordinator = CentralCoordinator(db)
    student_id = 1

    # Populate sample assistant query & integrated plan so all page branches render data
    coordinator.handle_assistant_query(student_id, "What career suits my current skills?")
    coordinator.run_integrated_career_workflow(student_id, create_tasks=True)

    handlers = {
        "Dashboard": render_dashboard,
        "AI Career Guidance": render_career_guidance,
        "Resume Analyzer": render_resume_analyzer,
        "Intelligent Job Matching": render_job_matching,
        "Smart Library": render_smart_library,
        "Autonomous Task Planner": render_task_planner,
        "Central AI Assistant": render_central_assistant,
        "Agent Activity Monitor": render_agent_monitor,
        "Career Roadmap": render_career_roadmap,
        "Progress Analytics": render_progress_analytics,
        "User Profile": render_user_profile,
        "Settings": render_settings,
    }

    assert list(handlers.keys()) == PAGES
    render_login_portal(coordinator)
    for page_name, handler in handlers.items():
        handler(coordinator, student_id)
