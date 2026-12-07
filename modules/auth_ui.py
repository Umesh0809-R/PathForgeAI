"""Full-bleed split-screen Login, Registration & Demo Access Portal."""

import json
import streamlit as st

from agents.central_coordinator import CentralCoordinator
from ai_engine.skill_extractor import SKILL_TAXONOMY, SkillExtractor
from modules.profile_settings import INTEREST_OPTIONS
from modules.ui_components import compact_html
from utils.auth import authenticate_user, hash_password


def _complete_login(student_id: int, full_name: str, username: str) -> None:
    st.session_state["authenticated"] = True
    st.session_state["active_student_id"] = student_id
    st.session_state["auth_full_name"] = full_name
    st.session_state["auth_username"] = username


def render_login_portal(coordinator: CentralCoordinator) -> None:
    """Render a full-screen split glassmorphic authentication portal."""
    # Hide sidebar chrome cleanly while on the login screen
    st.markdown(
        """
        <style>
            section[data-testid="stSidebar"] { display: none !important; }
            button[data-testid="collapsedControl"] { display: none !important; }
            .block-container { max-width: 1220px !important; padding-top: 2.2rem !important; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.15, 1.0], gap="large")

    with left_col:
        st.markdown(
            compact_html(
                """
                <div class="cs-auth-showcase">
                    <div class="cs-auth-pill-top">MULTI-AGENT AI PLATFORM · 100% LOCAL INTELLIGENCE</div>
                    <div style="display:flex;align-items:center;gap:0.9rem;margin:0.85rem 0 1rem 0;">
                        <div class="cs-brand-logo" style="width:52px;height:52px;font-size:1.3rem;">CS</div>
                        <div>
                            <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:2rem;font-weight:800;color:#F8FAFC;line-height:1.1;">CareerSphere AI</div>
                            <div style="font-size:0.92rem;color:#7DD3FC;">Autonomous Career, Recruitment, Library & Task System</div>
                        </div>
                    </div>
                    <p style="color:#CBD5E1;font-size:0.96rem;line-height:1.6;margin-bottom:1.25rem;">
                        Four specialized intelligent agents collaborate through one Central AI Coordinator
                        to map your skills, score live job compatibility, recommend targeted books, and build
                        a constraint-aware weekly study schedule.
                    </p>
                    <div class="cs-auth-agent-grid">
                        <div class="cs-auth-agent-tile" style="border-left:3px solid #38BDF8;">
                            <div class="cs-auth-tile-title">🧭 CareerPilot Agent</div>
                            <div class="cs-auth-tile-desc">Rule-Based Expert System + Decision Tree Career Classification &amp; 3-Phase Roadmaps</div>
                        </div>
                        <div class="cs-auth-agent-tile" style="border-left:3px solid #10B981;">
                            <div class="cs-auth-tile-title">💼 JobMatch AI Agent</div>
                            <div class="cs-auth-tile-desc">PyPDF Resume Extraction + TF-IDF Cosine Similarity &amp; Explainable Gap Scoring</div>
                        </div>
                        <div class="cs-auth-agent-tile" style="border-left:3px solid #818CF8;">
                            <div class="cs-auth-tile-title">📚 LibraryBot Agent</div>
                            <div class="cs-auth-tile-desc">Content-Based Book Filtering, Skill-Gap Mapping &amp; Smart Substitute Detection</div>
                        </div>
                        <div class="cs-auth-agent-tile" style="border-left:3px solid #F59E0B;">
                            <div class="cs-auth-tile-title">🗓️ TaskGenie Agent</div>
                            <div class="cs-auth-tile-desc">Utility-Based Priority Scoring, Overdue Alerts &amp; 7-Day Capacity Scheduling</div>
                        </div>
                    </div>
                    <div class="cs-auth-stats">
                        <span><b>8</b> Career Tracks</span>
                        <span>•</span>
                        <span><b>20</b> Curated Books</span>
                        <span>•</span>
                        <span><b>10</b> Sample Job Postings</span>
                        <span>•</span>
                        <span><b>Zero</b> Paid APIs Required</span>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    with right_col:
        st.markdown(
            """
            <div class="cs-auth-header">
                <div style="font-family:'Plus Jakarta Sans',sans-serif;font-size:1.4rem;font-weight:800;color:#F8FAFC;">
                    Access Your Workspace
                </div>
                <div style="font-size:0.86rem;color:#94A3B8;margin-top:0.2rem;">
                    Sign in with your account, register as a new student, or launch a demo profile.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        tab_signin, tab_register, tab_demo = st.tabs(
            ["🔐 Sign In", "✨ Create Account", "⚡ Quick Demo"]
        )

        with tab_signin:
            with st.form("login_form"):
                identifier = st.text_input(
                    "Username or Email",
                    placeholder="alex_rivera or alex.rivera@careersphere.edu",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                )
                submitted = st.form_submit_button(
                    "Sign In to CareerSphere AI →",
                    type="primary",
                    use_container_width=True,
                )

            if submitted:
                user_row = authenticate_user(coordinator.db, identifier, password)
                if user_row:
                    _complete_login(
                        user_row["student_id"],
                        user_row["full_name"],
                        user_row["username"],
                    )
                    st.success(f"Welcome back, {user_row['full_name']}!")
                    st.rerun()
                else:
                    st.error("Invalid username/email or password. Try Quick Demo or Create Account.")

        with tab_register:
            careers = coordinator.db.query_all(
                "SELECT id, title FROM career_paths ORDER BY id ASC"
            )
            career_titles = [c["title"] for c in careers]

            with st.form("register_form"):
                r1, r2 = st.columns(2)
                with r1:
                    full_name = st.text_input("Full Name", placeholder="Maya Chen")
                    username = st.text_input("Username", placeholder="maya_chen")
                    email = st.text_input("Email", placeholder="maya@careersphere.edu")
                with r2:
                    pw1 = st.text_input("Password", type="password", placeholder="Min 4 chars")
                    pw2 = st.text_input("Confirm Password", type="password")
                    edu_level = st.selectbox(
                        "Education Level",
                        ["High School", "Diploma", "Undergraduate", "Postgraduate", "PhD"],
                        index=2,
                    )

                degree = st.text_input("Degree / Major", value="B.Tech Computer Science")
                target_goal = st.selectbox("Target Career Goal", options=career_titles)
                init_skills = st.multiselect(
                    "Initial Skills",
                    options=sorted(SKILL_TAXONOMY.keys()),
                    default=["Python", "SQL"],
                )
                init_interests = st.multiselect(
                    "Interests",
                    options=INTEREST_OPTIONS,
                    default=["ai", "python"],
                )
                reg_submit = st.form_submit_button(
                    "Create Account & Launch Workspace →",
                    type="primary",
                    use_container_width=True,
                )

            if reg_submit:
                if not full_name.strip() or not username.strip() or not email.strip():
                    st.error("Full name, username, and email are required.")
                elif len(pw1) < 4:
                    st.error("Password must be at least 4 characters.")
                elif pw1 != pw2:
                    st.error("Passwords do not match.")
                else:
                    exists = coordinator.db.query_one(
                        "SELECT id FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
                        (username.strip(), email.strip()),
                    )
                    if exists:
                        st.error("That username or email is already registered.")
                    else:
                        u_id = coordinator.db.execute(
                            """
                            INSERT INTO users (username, email, full_name, password_hash, role)
                            VALUES (?, ?, ?, ?, 'student')
                            """,
                            (
                                username.strip(),
                                email.strip(),
                                full_name.strip(),
                                hash_password(pw1),
                            ),
                        )
                        chosen = next(c for c in careers if c["title"] == target_goal)
                        sid = coordinator.db.execute(
                            """
                            INSERT INTO student_profiles (
                                user_id, education_level, degree, interests,
                                target_career_id, target_career_name
                            ) VALUES (?, ?, ?, ?, ?, ?)
                            """,
                            (
                                u_id,
                                edu_level,
                                degree.strip(),
                                json.dumps(init_interests),
                                chosen["id"],
                                chosen["title"],
                            ),
                        )
                        ext = SkillExtractor()
                        for sk in init_skills:
                            coordinator.db.execute(
                                """
                                INSERT INTO skills (student_id, skill_name, category, proficiency, source, verified)
                                VALUES (?, ?, ?, 3, 'manual', 1)
                                """,
                                (sid, sk, ext.get_skill_category(sk)),
                            )
                        coordinator.sync_after_progress_update(sid, "New student registered")
                        _complete_login(sid, full_name.strip(), username.strip())
                        st.success(f"Account created for {full_name}! Launching dashboard...")
                        st.rerun()

        with tab_demo:
            st.caption("Instant 1-click access to pre-seeded student profiles (or use their credentials in Sign In):")
            demos = coordinator.db.query_all(
                """
                SELECT sp.id AS student_id, u.username, u.full_name, u.email,
                       sp.target_career_name, sp.degree
                FROM student_profiles sp
                JOIN users u ON sp.user_id = u.id
                WHERE u.username IN ('alex_rivera', 'priya_nair')
                ORDER BY sp.id ASC
                """
            )
            demo_pw = {"alex_rivera": "alex123", "priya_nair": "priya123"}
            for d in demos:
                st.markdown(
                    f"""
                    <div class="cs-card" style="padding:0.85rem 1rem;margin-bottom:0.5rem;border-left:3px solid #38BDF8;">
                        <div style="font-weight:700;color:#F8FAFC;">{d['full_name']} <span class="cs-badge cs-badge-blue">{d['target_career_name']}</span></div>
                        <div class="cs-muted">{d['degree']} · Login: <code>{d['username']}</code> / <code>{demo_pw.get(d['username'], '')}</code></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.button(
                    f"Launch as {d['full_name']} →",
                    key=f"demo_login_{d['username']}",
                    type="primary",
                    use_container_width=True,
                ):
                    _complete_login(d["student_id"], d["full_name"], d["username"])
                    st.rerun()
