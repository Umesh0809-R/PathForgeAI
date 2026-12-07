"""Pages 11 & 12: User Profile Management and System Settings."""

import json
import pandas as pd
import streamlit as st

from agents.central_coordinator import CentralCoordinator
from ai_engine.skill_extractor import SKILL_TAXONOMY, SkillExtractor
import config
from database.seed_data import initialize_and_seed
from modules.ui_components import render_badges, render_hero
from utils.helpers import safe_json_loads

INTEREST_OPTIONS = [
    "ai", "machine learning", "deep learning", "nlp", "data", "analytics",
    "statistics", "visualization", "python", "software", "web", "backend",
    "frontend", "cloud", "devops", "linux", "security", "research", "business",
]


def render_user_profile(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render Student Profile editor, Skills manager, and New Profile creator."""
    render_hero(
        "User Profile & Skill Inventory",
        "Manage academic credentials, interests, and technical/soft skills shared across all AI agents.",
    )

    profile = coordinator.get_student_profile(student_id)
    skills = coordinator.get_student_skills(student_id)
    careers = coordinator.db.query_all("SELECT id, title FROM career_paths ORDER BY id ASC")
    career_titles = [c["title"] for c in careers]

    tab_edit, tab_skills, tab_new = st.tabs(
        ["Edit Active Profile", "Manage Skills", "Create New Student Profile"]
    )

    with tab_edit:
        with st.form("edit_profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                full_name = st.text_input("Full Name", value=profile["full_name"])
                edu_level = st.selectbox(
                    "Education Level",
                    ["High School", "Diploma", "Undergraduate", "Postgraduate", "PhD"],
                    index=["High School", "Diploma", "Undergraduate", "Postgraduate", "PhD"].index(
                        profile["education_level"]
                    )
                    if profile["education_level"] in ["High School", "Diploma", "Undergraduate", "Postgraduate", "PhD"]
                    else 2,
                )
                degree = st.text_input("Degree / Program", value=profile["degree"])
                grad_year = st.number_input("Graduation Year", min_value=2020, max_value=2032, value=int(profile["graduation_year"]))
            with c2:
                gpa = st.number_input("GPA / CGPA (out of 10)", min_value=0.0, max_value=10.0, value=float(profile["gpa"] or 8.0), step=0.1)
                exp_years = st.number_input("Experience (Years)", min_value=0.0, max_value=20.0, value=float(profile["experience_years"] or 0.0), step=0.5)
                current_goal = profile.get("target_career_name") or career_titles[0]
                target_title = st.selectbox(
                    "Target Career Goal",
                    career_titles,
                    index=career_titles.index(current_goal) if current_goal in career_titles else 0,
                )
                current_interests = safe_json_loads(profile.get("interests"), [])
                interests = st.multiselect(
                    "Domain Interests",
                    options=sorted(set(INTEREST_OPTIONS + current_interests)),
                    default=current_interests,
                )
            bio = st.text_area("Academic & Career Bio", value=profile.get("bio") or "", height=90)
            save_btn = st.form_submit_button("Save Profile Changes", type="primary")

        if save_btn:
            chosen_career = next(c for c in careers if c["title"] == target_title)
            coordinator.db.execute(
                "UPDATE users SET full_name = ? WHERE id = ?",
                (full_name.strip() or profile["full_name"], profile["user_id"]),
            )
            coordinator.db.execute(
                """
                UPDATE student_profiles
                SET education_level = ?, degree = ?, graduation_year = ?, gpa = ?,
                    experience_years = ?, target_career_id = ?, target_career_name = ?,
                    interests = ?, bio = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (
                    edu_level,
                    degree.strip(),
                    int(grad_year),
                    float(gpa),
                    float(exp_years),
                    chosen_career["id"],
                    chosen_career["title"],
                    json.dumps(interests),
                    bio.strip(),
                    student_id,
                ),
            )
            coordinator.sync_after_progress_update(student_id, "Updated student profile")
            st.success("Profile updated and synchronized across all agents!")
            st.rerun()

    with tab_skills:
        st.subheader(f"Current Skills ({len(skills)})")
        if skills:
            st.markdown(
                render_badges([f"{s['skill_name']} (Lvl {s['proficiency']})" for s in skills], "blue"),
                unsafe_allow_html=True,
            )
            st.dataframe(
                pd.DataFrame(skills)[["skill_name", "category", "proficiency", "source", "updated_at"]],
                use_container_width=True,
                hide_index=True,
            )

        c_add, c_del = st.columns(2)
        with c_add:
            with st.form("add_skill_form"):
                st.markdown("**Add or Update Skill**")
                known_skills = sorted(SKILL_TAXONOMY.keys())
                s_choice = st.selectbox("Select Canonical Skill", options=["Custom..."] + known_skills)
                s_custom = st.text_input("Or Enter Custom Skill Name", placeholder="e.g., FastAPI")
                s_cat = st.selectbox("Category", ["Technical", "Domain", "Tool", "Soft"])
                s_prof = st.slider("Proficiency (1=Beginner, 5=Expert)", 1, 5, 3)
                if st.form_submit_button("Save Skill", type="primary"):
                    raw_name = s_custom.strip() if s_choice == "Custom..." else s_choice
                    if not raw_name:
                        st.error("Please enter a skill name.")
                    else:
                        canonical = SkillExtractor().canonicalize(raw_name)
                        coordinator.db.execute(
                            """
                            INSERT INTO skills (student_id, skill_name, category, proficiency, source, verified)
                            VALUES (?, ?, ?, ?, 'manual', 1)
                            ON CONFLICT(student_id, skill_name) DO UPDATE SET
                                category = excluded.category,
                                proficiency = excluded.proficiency,
                                updated_at = datetime('now')
                            """,
                            (student_id, canonical, s_cat, int(s_prof)),
                        )
                        coordinator.sync_after_progress_update(student_id, f"Saved skill {canonical}")
                        st.success(f"Saved skill '{canonical}' (Level {s_prof}/5).")
                        st.rerun()
        with c_del:
            if skills:
                with st.form("remove_skill_form"):
                    st.markdown("**Remove Skill**")
                    del_name = st.selectbox("Select Skill to Remove", options=[s["skill_name"] for s in skills])
                    if st.form_submit_button("Remove Selected Skill"):
                        coordinator.db.execute(
                            "DELETE FROM skills WHERE student_id = ? AND skill_name = ?",
                            (student_id, del_name),
                        )
                        coordinator.sync_after_progress_update(student_id, f"Removed skill {del_name}")
                        st.warning(f"Removed '{del_name}'.")
                        st.rerun()

    with tab_new:
        with st.form("create_student_form"):
            st.markdown("**Register a Brand-New Student Account**")
            n_name = st.text_input("Full Name", placeholder="e.g., Maya Chen")
            n_user = st.text_input("Username", placeholder="e.g., maya_chen")
            n_email = st.text_input("Email", placeholder="e.g., maya@careersphere.edu")
            n_deg = st.text_input("Degree", value="B.Tech Computer Science")
            n_goal = st.selectbox("Target Career", career_titles)
            n_skills = st.multiselect("Initial Skills", options=sorted(SKILL_TAXONOMY.keys()), default=["Python", "SQL"])
            n_interests = st.multiselect("Interests", options=INTEREST_OPTIONS, default=["ai", "python"])
            if st.form_submit_button("Create Student Profile", type="primary"):
                if not n_name.strip() or not n_user.strip() or not n_email.strip():
                    st.error("Full name, username, and email are required.")
                else:
                    exists = coordinator.db.query_one(
                        "SELECT id FROM users WHERE username = ? OR email = ?",
                        (n_user.strip(), n_email.strip()),
                    )
                    if exists:
                        st.error("Username or email already exists.")
                    else:
                        u_id = coordinator.db.execute(
                            "INSERT INTO users (username, email, full_name, role) VALUES (?, ?, ?, 'student')",
                            (n_user.strip(), n_email.strip(), n_name.strip()),
                        )
                        chosen = next(c for c in careers if c["title"] == n_goal)
                        new_sid = coordinator.db.execute(
                            """
                            INSERT INTO student_profiles (
                                user_id, degree, interests, target_career_id, target_career_name
                            ) VALUES (?, ?, ?, ?, ?)
                            """,
                            (u_id, n_deg.strip(), json.dumps(n_interests), chosen["id"], chosen["title"]),
                        )
                        ext = SkillExtractor()
                        for sk in n_skills:
                            coordinator.db.execute(
                                "INSERT INTO skills (student_id, skill_name, category, proficiency, source, verified) VALUES (?, ?, ?, 3, 'manual', 1)",
                                (new_sid, sk, ext.get_skill_category(sk)),
                            )
                        coordinator.sync_after_progress_update(new_sid, "New student profile created")
                        st.session_state["active_student_id"] = new_sid
                        st.success(f"Created profile for {n_name}! Switched active student.")
                        st.rerun()


def render_settings(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render Scheduling Preferences, AI Engine Parameters, and Database Maintenance."""
    render_hero(
        "Settings & System Configuration",
        "Configure TaskGenie scheduling constraints, inspect local AI engine parameters, and manage SQLite state.",
    )

    profile = coordinator.get_student_profile(student_id)
    with st.form("schedule_prefs_form"):
        st.subheader("TaskGenie Scheduling Constraints")
        daily_hours = st.slider(
            "Daily Study / Career Prep Budget (hours/day)",
            min_value=1.0,
            max_value=10.0,
            value=float(profile.get("daily_study_hours") or 3.0),
            step=0.5,
        )
        time_opts = ["Morning", "Afternoon", "Evening", "Night"]
        curr_time = profile.get("preferred_study_time") or "Evening"
        pref_time = st.selectbox(
            "Preferred Daily Focus Window",
            options=time_opts,
            index=time_opts.index(curr_time) if curr_time in time_opts else 2,
        )
        if st.form_submit_button("Save Scheduling Settings", type="primary"):
            coordinator.db.execute(
                """
                UPDATE student_profiles
                SET daily_study_hours = ?, preferred_study_time = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (daily_hours, pref_time, student_id),
            )
            coordinator.task_genie.prioritize_and_schedule(student_id, log_action=True)
            st.success("Scheduling constraints updated and TaskGenie schedule recomputed.")
            st.rerun()

    st.subheader("Local AI Engine Weights (Active Configuration)")
    c1, c2 = st.columns(2)
    with c1:
        st.json({"TaskGenie Utility Weights": config.DEFAULT_TASK_WEIGHTS})
    with c2:
        st.json({"JobMatch AI Weights": config.DEFAULT_JOB_MATCH_WEIGHTS})

    st.subheader("Database Diagnostics")
    counts = {
        tbl: coordinator.db.query_one(f"SELECT COUNT(*) AS cnt FROM {tbl}")["cnt"]
        for tbl in (
            "users", "student_profiles", "skills", "career_paths", "resumes",
            "job_descriptions", "job_matches", "books", "borrow_records",
            "tasks", "learning_roadmaps", "progress_records", "agent_activity_logs", "user_feedback",
        )
    }
    st.dataframe(
        pd.DataFrame([{"Table": k, "Row Count": v} for k, v in counts.items()]),
        use_container_width=True,
        hide_index=True,
    )

    if st.button("Ensure Seed Reference Data Integrity"):
        initialize_and_seed(coordinator.db)
        st.success("Verified all database tables and reference data.")
