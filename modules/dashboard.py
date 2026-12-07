"""Page 1: Executive Dashboard powered by live SQLite & Multi-Agent summaries."""

import html
import streamlit as st

from agents.central_coordinator import CentralCoordinator
from modules.ui_components import (
    build_learning_progress_chart,
    build_readiness_gauge,
    build_skill_gap_radar,
    build_task_completion_chart,
    render_agent_mesh_strip,
    render_badges,
    render_hero,
    render_kpi_card,
)


def render_dashboard(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render the executive home dashboard with live database metrics and 4 interactive charts."""
    summary = coordinator.get_student_dashboard_summary(student_id)
    profile = summary["profile"]

    render_hero(
        title=f"Welcome back, {profile['full_name']}",
        subtitle=(
            f"Target Track: {summary['target_career_name']}  •  "
            f"{profile['degree']} ({profile['education_level']})  •  "
            f"Daily Study Budget: {profile['daily_study_hours']}h ({profile['preferred_study_time']})"
        ),
        eyebrow="EXECUTIVE CAREER COMMAND CENTER",
        avatar_text=profile["full_name"],
        right_label="Career Readiness",
        right_value=f"{summary['readiness_score']:.1f}%",
        readiness_ring_pct=summary["readiness_score"],
    )

    # Top KPI Row (5 color-coded cards with progress indicators)
    total_tasks = summary["tasks_completed"] + summary["tasks_pending"]
    task_pct = (summary["tasks_completed"] / total_tasks * 100.0) if total_tasks > 0 else 100.0

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card(
            label="Career Readiness",
            value=f"{summary['readiness_score']:.1f}%",
            delta=summary["target_career_name"],
            accent="#38BDF8",
            tag="GOAL",
            progress_pct=summary["readiness_score"],
        )
    with c2:
        render_kpi_card(
            label="Skills Verified",
            value=str(summary["skills_count"]),
            delta="Profile & Resume Taxonomy",
            accent="#818CF8",
            tag="NLP",
            progress_pct=min(100.0, summary["skills_count"] * 10.0),
        )
    with c3:
        render_kpi_card(
            label="Top Job Match",
            value=f"{summary['best_job_match']:.1f}%",
            delta=f"Relevant Avg: {summary['avg_job_match']:.1f}%",
            accent="#10B981",
            tag="TF-IDF",
            progress_pct=summary["best_job_match"],
        )
    with c4:
        render_kpi_card(
            label="Tasks Velocity",
            value=f"{summary['tasks_completed']}/{total_tasks}",
            delta=f"{summary['overdue_count']} overdue priority",
            accent="#F59E0B" if summary["overdue_count"] > 0 else "#10B981",
            tag="UTILITY",
            progress_pct=task_pct,
        )
    with c5:
        render_kpi_card(
            label="Library Loans",
            value=str(summary["books_borrowed_active"]),
            delta=f"{len(summary['recommended_books'])} tailored picks",
            accent="#60A5FA",
            tag="BOOKS",
            progress_pct=min(100.0, max(25.0, len(summary["recommended_books"]) * 20.0)),
        )

    # Live Multi-Agent Mesh Status Strip
    render_agent_mesh_strip(summary)

    # Integrated Multi-Agent Quick Action Bar
    action_col, info_col = st.columns([2.3, 5.7])
    with action_col:
        if st.button("⚡ Run Integrated Multi-Agent Plan", type="primary", use_container_width=True):
            with st.spinner("Coordinating CareerPilot, JobMatch AI, LibraryBot & TaskGenie..."):
                plan = coordinator.run_integrated_career_workflow(student_id, create_tasks=True)
            st.success(
                f"Unified plan synced! Readiness: {plan['readiness_score']}% | "
                f"Created {len(plan['created_task_ids'])} task(s). Next: {plan['next_best_action']}"
            )
            st.rerun()
    with info_col:
        top_task = summary["ranked_tasks"][0] if summary["ranked_tasks"] else None
        if top_task:
            st.info(
                f"**TaskGenie Next Recommended Action:** {top_task['title']} "
                f"(Utility Score: **{top_task['utility_score']}** • Due **{top_task['deadline']}**)"
            )
        else:
            st.success("All scheduled tasks are completed! Generate new roadmap milestones anytime.")

    # Visualizations Row 1: Readiness Gauge + Skill Competency Radar
    ch1, ch2 = st.columns(2)
    with ch1:
        st.plotly_chart(
            build_readiness_gauge(summary["readiness_score"], summary["target_career_name"]),
            use_container_width=True,
        )
    with ch2:
        st.plotly_chart(
            build_skill_gap_radar(summary["target_career"], summary["skills"]),
            use_container_width=True,
        )

    # Visualizations Row 2: Task Completion + Learning Trajectory
    ch3, ch4 = st.columns(2)
    with ch3:
        st.plotly_chart(
            build_task_completion_chart(summary["ranked_tasks"], summary["completed_tasks"]),
            use_container_width=True,
        )
    with ch4:
        st.plotly_chart(
            build_learning_progress_chart(summary["progress_history"]),
            use_container_width=True,
        )

    # Bottom Structured Intelligence Cards
    p1, p2, p3 = st.columns(3)
    with p1:
        items_html = ""
        for idx, rec in enumerate(summary["career_recommendations"][:3]):
            accent = "#38BDF8" if idx == 0 else "#2563EB" if idx == 1 else "#818CF8"
            items_html += (
                f'<div class="cs-list-item" style="--item-accent:{accent};">'
                f'<div style="display:flex;justify-content:space-between;font-weight:700;">'
                f'<span>{html.escape(rec["title"])}</span>'
                f'<span style="color:{accent};font-family:JetBrains Mono,monospace;">{rec["composite_score"]}%</span>'
                f'</div>'
                f'<div class="cs-muted">Skills {rec["skill_match_score"]}% · Rules {rec["expert_rule_score"]}% · DT {rec["decision_tree_prob"]}%</div>'
                f'<div class="cs-progress-track"><div class="cs-progress-fill" style="width:{rec["composite_score"]}%;background:{accent};"></div></div>'
                f'</div>'
            )
        st.markdown(
            f'<div class="cs-card"><div class="cs-card-title"><span>🧭 Top Career Paths</span><span class="cs-badge cs-badge-blue">CareerPilot</span></div>{items_html}</div>',
            unsafe_allow_html=True,
        )

    with p2:
        books_html = ""
        for book in summary["recommended_books"][:3]:
            avail_cls = "green" if book["is_available"] else "red"
            avail_txt = f"{book['available_copies']} avail" if book["is_available"] else "Out of stock"
            accent = "#10B981" if book["is_available"] else "#EF4444"
            books_html += (
                f'<div class="cs-list-item" style="--item-accent:{accent};">'
                f'<div style="font-weight:700;">{html.escape(book["title"])}</div>'
                f'<div style="margin:0.2rem 0;">{render_badges([f"{book["match_score"]}% Match", avail_txt], avail_cls)}</div>'
                f'<div class="cs-muted">{html.escape(book["reason"])}</div>'
                f'</div>'
            )
        st.markdown(
            f'<div class="cs-card"><div class="cs-card-title"><span>📚 LibraryBot Picks</span><span class="cs-badge cs-badge-green">TF-IDF</span></div>{books_html}</div>',
            unsafe_allow_html=True,
        )

    with p3:
        tasks_html = ""
        for task in summary["ranked_tasks"][:3]:
            badge_var = "red" if task["is_overdue"] else "amber" if task["days_remaining"] <= 2 else "blue"
            accent = "#EF4444" if task["is_overdue"] else "#F59E0B" if task["days_remaining"] <= 2 else "#38BDF8"
            status_lbl = "OVERDUE" if task["is_overdue"] else f"Due {task['deadline']}"
            tasks_html += (
                f'<div class="cs-list-item" style="--item-accent:{accent};">'
                f'<div style="font-weight:700;">{html.escape(task["title"])}</div>'
                f'<div style="margin-top:0.25rem;">{render_badges([status_lbl, f"Utility {task["utility_score"]}", f"{task["estimated_hours"]}h"], badge_var)}</div>'
                f'</div>'
            )
        if not tasks_html:
            tasks_html = '<div class="cs-muted">No pending deadlines!</div>'
        st.markdown(
            f'<div class="cs-card"><div class="cs-card-title"><span>🗓️ Priority Deadlines</span><span class="cs-badge cs-badge-amber">TaskGenie</span></div>{tasks_html}</div>',
            unsafe_allow_html=True,
        )
