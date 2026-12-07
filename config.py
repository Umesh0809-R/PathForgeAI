"""Configuration constants and settings for CareerSphere AI."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATABASE_DIR = BASE_DIR / "database"
ASSETS_DIR = BASE_DIR / "assets"
LOGS_DIR = BASE_DIR / "logs"
UPLOADS_DIR = BASE_DIR / "uploads"

DB_PATH = DATABASE_DIR / "careersphere.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
STYLES_PATH = ASSETS_DIR / "styles.css"

APP_TITLE = "CareerSphere AI"
APP_SUBTITLE = "Multi-Agent Intelligent Career, Recruitment, Library & Task System"
APP_VERSION = "1.0.0"

# Agent identifiers
AGENT_CENTRAL = "CentralCoordinator"
AGENT_CAREER = "CareerPilot"
AGENT_JOB = "JobMatchAI"
AGENT_LIBRARY = "LibraryBot"
AGENT_TASK = "TaskGenie"

# Default utility weights for TaskGenie
DEFAULT_TASK_WEIGHTS = {
    "urgency": 0.35,
    "importance": 0.30,
    "goal_alignment": 0.25,
    "effort_efficiency": 0.10,
}

# Default matching weights for JobMatch AI
DEFAULT_JOB_MATCH_WEIGHTS = {
    "tfidf_similarity": 0.40,
    "required_skill_coverage": 0.40,
    "preferred_skill_coverage": 0.10,
    "experience_education_fit": 0.10,
}

# Scheduling defaults
DEFAULT_DAILY_STUDY_HOURS = 3.0
DEFAULT_WORK_DAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

# Theme palette (Dark Navy & Blue)
THEME = {
    "bg_primary": "#070D19",
    "bg_secondary": "#0F172A",
    "bg_card": "#131F36",
    "bg_card_alt": "#1A2945",
    "border": "#243656",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "accent_blue": "#38BDF8",
    "accent_primary": "#2563EB",
    "accent_indigo": "#6366F1",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
}

for _dir in (DATA_DIR, DATABASE_DIR, ASSETS_DIR, LOGS_DIR, UPLOADS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
