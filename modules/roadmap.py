"""Page 9: Career Roadmap & 6-Step Cross-Agent Intelligence Workflow."""

import html
import streamlit as st

from agents.central_coordinator import CentralCoordinator
from modules.ui_components import compact_html, render_badges, render_hero


def render_career_roadmap(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render 3-phase Career Roadmap and execute Cross-Agent Intelligence pipeline."""
    render_hero(
        title="Career Roadmap & Cross-Agent Intelligence",
        subtitle="Orchestrates CareerPilot, JobMatch AI, LibraryBot, and TaskGenie into one unified career development plan.",
        eyebrow="CROSS-AGENT PIPELINE",
    )

    profile = coordinator.get_student_profile(student_id)
    careers = coordinator.db.query_all("SELECT id, title FROM career_paths ORDER BY id ASC")
    career_titles = [c["title"] for c in careers]
    default_title = profile.get("target_career_name") or career_titles[0]

    col1, col2, col3 = st.columns([3, 1.5, 2.0])
    with col1:
        chosen_title = st.selectbox(
            "Target Career for Integrated Plan",
            options=career_titles,
            index=career_titles.index(default_title) if default_title in career_titles else 0,
        )
    with col2:
        st.write("")
        create_tasks = st.checkbox("Auto-create roadmap tasks", value=True)
    with col3:
        st.write("")
        run_btn = st.button("⚡ Execute 6-Step Cross-Agent Plan", type="primary", use_container_width=True)

    if run_btn:
        with st.spinner("Running Cross-Agent Intelligence across all 4 agents..."):
            plan = coordinator.run_integrated_career_workflow(
                student_id=student_id,
                target_career_title=chosen_title,
                create_tasks=create_tasks,
            )
        st.session_state[f"last_integrated_plan_{student_id}"] = plan
        st.success(
            f"Unified plan generated for **{plan['target_career']['title']}**! "
            f"Readiness: **{plan['readiness_score']}%** | Created {len(plan['created_task_ids'])} task(s)."
        )

    plan = st.session_state.get(f"last_integrated_plan_{student_id}")
    if plan:
        st.subheader("Cross-Agent Execution Breakdown (Steps 1 – 5)")
        s1, s2 = st.columns(2)
        with s1:
            missing_badges = render_badges(
                [m["skill_name"] for m in plan["target_career"]["missing_skills"]] or ["All Core Covered"],
                "amber",
            )
            st.markdown(
                f"""
                <div class="cs-card" style="border-top:3px solid #38BDF8;">
                    <div class="cs-card-title"><span>Step 1: CareerPilot Skill Gap</span><span class="cs-badge cs-badge-blue">{plan['target_career']['composite_score']}% Ready</span></div>
                    <div style="margin-top:0.4rem;">{missing_badges}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with s2:
            ind = plan["industry_analysis"]
            ind_badges = render_badges(ind["industry_missing_skills"] or ["None"], "red")
            st.markdown(
                f"""
                <div class="cs-card" style="border-top:3px solid #818CF8;">
                    <div class="cs-card-title"><span>Step 2: JobMatch AI Industry Gaps</span><span class="cs-badge cs-badge-indigo">Avg Match {ind['avg_relevant_match']}%</span></div>
                    <div style="margin-top:0.4rem;">{ind_badges}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        s3, s4 = st.columns(2)
        with s3:
            books_html = "".join(
                f'<div class="cs-list-item" style="--item-accent:#10B981;"><b>{html.escape(b["title"])}</b> ({b["match_score"]}%)<div class="cs-muted">{html.escape(b["reason"])}</div></div>'
                for b in plan["book_recommendations"][:3]
            )
            st.markdown(
                f'<div class="cs-card" style="border-top:3px solid #10B981;"><div class="cs-card-title">Step 3: LibraryBot Resources</div>{books_html}</div>',
                unsafe_allow_html=True,
            )
        with s4:
            sched_html = ""
            nt = plan["task_plan"]["next_recommended_task"]
            if nt:
                sched_html += f'<div class="cs-list-item" style="--item-accent:#F59E0B;"><b>Top Priority:</b> {html.escape(nt["title"])} (Utility {nt["utility_score"]})</div>'
            for entry in plan["task_plan"]["weekly_schedule"][:3]:
                sched_html += f'<div class="cs-list-item" style="--item-accent:#38BDF8;"><b>{entry["day_name"]}</b>: {html.escape(entry["task_title"])} ({entry["allocated_hours"]}h)</div>'
            st.markdown(
                f'<div class="cs-card" style="border-top:3px solid #F59E0B;"><div class="cs-card-title">Step 4: TaskGenie Schedule</div>{sched_html}</div>',
                unsafe_allow_html=True,
            )

        st.info(f"**Step 5 — Central Coordinator Next Best Action:** {plan['next_best_action']}")

    # Display persisted 3-phase roadmap in modern side-by-side timeline cards
    st.subheader("Saved 3-Phase Career Learning Roadmap")
    saved_phases = coordinator.career_pilot.get_saved_roadmap(student_id)
    if not saved_phases:
        if st.button("Generate Initial Roadmap from Current Goal"):
            coordinator.career_pilot.generate_and_save_roadmap(student_id, chosen_title)
            st.rerun()
    else:
        phase_cols = st.columns(len(saved_phases))
        for col, phase in zip(phase_cols, saved_phases):
            status_color = (
                "#10B981"
                if phase["status"] == "completed"
                else "#38BDF8"
                if phase["status"] == "in_progress"
                else "#818CF8"
            )
            with col:
                st.markdown(
                    compact_html(
                        f"""
                        <div class="cs-card" style="border-top:3px solid {status_color};">
                            <div class="cs-card-title">
                                <span>Phase {phase['phase_number']}</span>
                                <span class="cs-badge cs-badge-blue">{phase['estimated_weeks']} Weeks</span>
                            </div>
                            <div style="font-weight:700;margin-bottom:0.45rem;">{html.escape(phase['phase_title'])}</div>
                            <div style="margin-bottom:0.35rem;">{render_badges(phase['target_skills'], 'blue')}</div>
                            <div style="margin-bottom:0.5rem;">{render_badges(phase['recommended_resources'], 'green')}</div>
                            <div class="cs-progress-track">
                                <div class="cs-progress-fill" style="width:{phase['completion_pct']}%;background:{status_color};"></div>
                            </div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
                new_status = st.selectbox(
                    "Status",
                    options=["pending", "in_progress", "completed"],
                    index=["pending", "in_progress", "completed"].index(phase["status"]),
                    key=f"phase_status_{phase['id']}",
                )
                if new_status != phase["status"]:
                    pct = 100.0 if new_status == "completed" else 50.0 if new_status == "in_progress" else 0.0
                    coordinator.db.execute(
                        "UPDATE learning_roadmaps SET status = ?, completion_pct = ?, updated_at = datetime('now') WHERE id = ?",
                        (new_status, pct, phase["id"]),
                    )
                    coordinator.sync_after_progress_update(
                        student_id, f"Roadmap phase {phase['phase_number']} -> {new_status}"
                    )
                    st.rerun()
