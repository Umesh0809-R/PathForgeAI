"""CareerSphere AI — Main Streamlit Application Entry Point with Auth Portal."""

import html
import streamlit as st

import config
from agents.central_coordinator import CentralCoordinator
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
from modules.ui_components import compact_html

PAGES = [
    "Dashboard",
    "AI Career Guidance",
    "Resume Analyzer",
    "Intelligent Job Matching",
    "Smart Library",
    "Autonomous Task Planner",
    "Central AI Assistant",
    "Agent Activity Monitor",
    "Career Roadmap",
    "Progress Analytics",
    "User Profile",
    "Settings",
]

PAGE_ICONS = {
    "Dashboard": "⚡",
    "AI Career Guidance": "🧭",
    "Resume Analyzer": "📄",
    "Intelligent Job Matching": "💼",
    "Smart Library": "📚",
    "Autonomous Task Planner": "🗓️",
    "Central AI Assistant": "🤖",
    "Agent Activity Monitor": "📡",
    "Career Roadmap": "🗺️",
    "Progress Analytics": "📈",
    "User Profile": "👤",
    "Settings": "⚙️",
}


def load_custom_css() -> None:
    """Inject custom dark-aurora executive CSS styling."""
    if config.STYLES_PATH.exists():
        css = config.STYLES_PATH.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_resource
def get_coordinator() -> CentralCoordinator:
    """Initialize SQLite schema, seed data if empty, and build CentralCoordinator."""
    db = initialize_and_seed()
    return CentralCoordinator(db)


def main() -> None:
    st.set_page_config(
        page_title=f"{config.APP_TITLE} — Multi-Agent Career System",
        page_icon="🎯",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    load_custom_css()

    coordinator = get_coordinator()

    # Authentication Gate: show dedicated Login / Registration Portal before workspace
    if not st.session_state.get("authenticated", False):
        render_login_portal(coordinator)
        return

    sid = st.session_state.get("active_student_id")
    active_stu = coordinator.db.query_one(
        """
        SELECT sp.id, u.full_name, u.username, u.email, sp.target_career_name, sp.degree
        FROM student_profiles sp
        JOIN users u ON sp.user_id = u.id
        WHERE sp.id = ?
        """,
        (sid,),
    )
    if not active_stu:
        st.session_state["authenticated"] = False
        st.rerun()
        return

    initials = "".join(p[0].upper() for p in active_stu["full_name"].split()[:2]) or "CS"

    with st.sidebar:
        st.markdown(
            compact_html(
                f"""
                <div class="cs-brand-box">
                    <div class="cs-brand-logo">CS</div>
                    <div>
                        <div class="cs-brand-name">{html.escape(config.APP_TITLE)}</div>
                        <div class="cs-brand-tag">Multi-Agent Intelligence v{html.escape(config.APP_VERSION)}</div>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        st.markdown(
            compact_html(
                f"""
                <div class="cs-sidebar-student">
                    <div style="display:flex;align-items:center;gap:0.6rem;">
                        <div class="cs-avatar" style="width:36px;height:36px;font-size:0.85rem;border-radius:10px;">{html.escape(initials)}</div>
                        <div>
                            <div style="font-weight:700;font-size:0.88rem;color:#F8FAFC;">{html.escape(active_stu['full_name'])}</div>
                            <div style="font-size:0.74rem;color:#7DD3FC;">@{html.escape(active_stu['username'])}</div>
                        </div>
                    </div>
                    <div class="cs-sidebar-student-role" style="margin-top:0.45rem;">
                        🎯 {html.escape(active_stu.get('target_career_name') or 'Select Career Goal')}
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        selected_page = st.radio(
            "Workspace Navigation",
            options=PAGES,
            index=0,
            format_func=lambda p: f"{PAGE_ICONS.get(p, '•')}  {p}",
        )

        st.divider()
        if st.button("🚪 Sign Out / Switch Account", use_container_width=True):
            st.session_state["authenticated"] = False
            st.session_state.pop("active_student_id", None)
            st.rerun()

        st.caption("5 Autonomous Agents Online · Local AI")

    # Top Breadcrumb Bar
    st.markdown(
        f"""
        <div class="cs-topbar">
            <span><strong>{html.escape(config.APP_TITLE)}</strong> &nbsp;/&nbsp; {html.escape(PAGE_ICONS.get(selected_page, ''))} <strong>{html.escape(selected_page)}</strong></span>
            <span>Signed in as <strong>{html.escape(active_stu['full_name'])}</strong> &nbsp;·&nbsp; Goal: <strong>{html.escape(active_stu.get('target_career_name') or 'Unset')}</strong></span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page_handlers = {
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
    page_handlers[selected_page](coordinator, sid)


if __name__ == "__main__":
    main()
