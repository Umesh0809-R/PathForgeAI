# CareerSphere AI

## Live Demo

[Click here to run CareerSphere AI](https://pathforgeai-zxmvuewdnnrwfnrmryybs9.streamlit.app/)

## Source Code
This repository contains the complete source code.

**A Multi-Agent Intelligent Student Career Guidance, Recruitment, Library Recommendation, and Autonomous Task Management System**

CareerSphere AI is a 100% locally executable Python + Streamlit multi-agent artificial intelligence platform designed to help students and job seekers manage career preparation, resume-to-job matching, targeted technical reading, and autonomous task scheduling under one coordinated intelligence.

---

## Multi-Agent Architecture

| Agent | Agent Paradigm | Core AI Algorithms |
|---|---|---|
| **Central AI Coordinator** (`CentralCoordinator`) | Hierarchical Multi-Agent Orchestrator | TF-IDF + Logistic Regression Intent Classifier, Cross-Agent Synthesis, Adaptive Feedback Loop |
| **CareerPilot** (`CareerPilotAgent`) | Goal-Based & Knowledge-Based Agent | Forward-Chaining Rule-Based Expert System, `DecisionTreeClassifier` (CART), Weighted Skill-Gap Reasoning |
| **JobMatch AI** (`JobMatchAgent`) | NLP & Explainable Matching Agent | PyPDF Text Extraction, Canonical Skill Taxonomy Extractor, TF-IDF + Cosine Similarity, Explainable Composite Scoring |
| **LibraryBot** (`LibraryBotAgent`) | Content-Based Recommendation Agent | TF-IDF + Cosine Similarity, Skill-to-Book Relevance Ranking, Out-of-Stock Substitute Similarity Search |
| **TaskGenie** (`TaskGenieAgent`) | Utility-Based & Constraint-Scheduling Agent | Multi-Attribute Utility Scoring (Urgency, Importance, Goal Alignment, Effort), Eisenhower Classification, 7-Day Capacity-Constrained Bin Packing |

---

## Project Structure

```text
CareerSphere_AI/
├── app.py                          # Streamlit 12-page application entry point
├── config.py                       # Paths, agent IDs, weights, and UI theme palette
├── requirements.txt                # Python dependencies
├── README.md                       # Quickstart & project overview
├── docs/
│   └── ACADEMIC_DOCUMENTATION.md   # Complete Academic AI Report & Viva Guide
├── agents/
│   ├── __init__.py
│   ├── base_agent.py               # Shared Perception & Activity Logging base class
│   ├── central_coordinator.py      # Intent routing & 6-step Cross-Agent workflow
│   ├── career_pilot.py             # Career guidance & roadmap persistence
│   ├── job_match.py                # Resume parsing & job compatibility scoring
│   ├── library_bot.py              # Book recommendation, borrowing & substitutes
│   └── task_genie.py               # Utility scoring & constrained weekly schedule
├── ai_engine/
│   ├── intent_classifier.py        # Local TF-IDF + LogisticRegression NLU router
│   ├── skill_extractor.py          # Canonical skill & resume entity extractor
│   ├── recommendation_engine.py    # Career Decision Tree + Rules & Book TF-IDF
│   ├── matching_engine.py          # Explainable JobMatch scoring engine
│   ├── decision_engine.py          # TaskGenie utility & constraint scheduler
│   └── feedback_engine.py          # Adaptive weight adjustment from user feedback
├── database/
│   ├── db_connection.py            # SQLite connection & query manager
│   ├── schema.sql                  # 16 normalized relational tables + FK constraints
│   └── seed_data.py                # Idempotent seeding of careers, jobs, books & demo users
├── modules/
│   ├── ui_components.py            # Dark navy KPI cards, badges, Plotly themes, feedback UI
│   ├── dashboard.py                # Page 1: Dashboard
│   ├── career.py                   # Page 2: AI Career Guidance
│   ├── resume.py                   # Page 3: Resume Analyzer
│   ├── jobs.py                     # Page 4: Intelligent Job Matching
│   ├── library.py                  # Page 5: Smart Library
│   ├── tasks.py                    # Page 6: Autonomous Task Planner
│   ├── assistant.py                # Page 7: Central AI Assistant
│   ├── monitor.py                  # Page 8: Agent Activity Monitor
│   ├── roadmap.py                  # Page 9: Career Roadmap
│   ├── analytics.py                # Page 10: Progress Analytics
│   └── profile_settings.py         # Pages 11 & 12: User Profile & Settings
├── utils/
│   ├── pdf_parser.py               # PyPDF extraction & demo PDF resume generator
│   ├── text_processor.py           # Tokenization & stopword normalization
│   └── helpers.py                  # JSON, date, and logging helpers
├── data/
│   ├── career_skills.csv
│   ├── sample_jobs.csv
│   └── sample_books.csv
├── assets/
│   └── styles.css                  # Dark navy & blue Streamlit theme
└── tests/
    ├── test_database.py
    ├── test_ai_engine.py
    └── test_agents.py
```

---

## Quickstart & Run Commands

1. **Create / Activate Virtual Environment & Install Dependencies**:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Run Automated Test Suite**:
   ```bash
   pytest -v
   ```

3. **Launch the Streamlit Application**:
   ```bash
   streamlit run app.py
   ```

---

## Key Capabilities & Viva Highlights

- **100% Offline & Free Local AI**: Uses Scikit-learn, Pandas, NumPy, PyPDF, and SQLite with zero external paid API keys required.
- **Cross-Agent 6-Step Workflow**: CareerPilot identifies career gaps -> JobMatch AI pulls industry job gaps -> LibraryBot maps missing skills to textbooks -> TaskGenie schedules concrete study blocks -> Central Coordinator synthesizes readiness & updates recommendations dynamically on task completion.
- **Full Transparency**: Every agent decision is recorded in `agent_activity_logs` (`Perception -> Reasoning -> Decision -> Recommended Action`) and inspectable in the **Agent Activity Monitor** page.
- **Adaptive Feedback Loop**: Clicking **Helpful** or **Not Relevant** stores feedback in `user_feedback` and adjusts future career, job, book, and task rankings for that student.
