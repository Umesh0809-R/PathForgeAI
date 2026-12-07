"""Page 6: Autonomous Task Planner powered by TaskGenie Agent."""

from datetime import datetime, timedelta
import html
import pandas as pd
import streamlit as st

import config
from agents.central_coordinator import CentralCoordinator
from modules.ui_components import (
    compact_html,
    render_badges,
    render_feedback_widget,
    render_hero,
    render_kpi_card,
)


def render_task_planner(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render Utility-Based Task Prioritization, Overdue Detection & Weekly Scheduling."""
    render_hero(
        title="Autonomous Task Planner — TaskGenie Agent",
        subtitle="Utility-based task ranking (Urgency + Importance + Goal Alignment + Effort) & constrained 7-day scheduling.",
        eyebrow="UTILITY-BASED AUTONOMOUS SCHEDULER",
    )

    plan = coordinator.task_genie.prioritize_and_schedule(student_id, log_action=False)
    total_hours = sum(float(t.get("estimated_hours", 0.0)) for t in plan["ranked_tasks"])

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Pending Tasks", str(len(plan["ranked_tasks"])), "Active backlog", accent="#38BDF8", tag="QUEUE")
    with k2:
        render_kpi_card("Overdue Alerts", str(len(plan["overdue_tasks"])), "Immediate priority", accent="#EF4444" if plan["overdue_tasks"] else "#10B981", tag="URGENT")
    with k3:
        render_kpi_card("Weekly Workload", f"{total_hours:.1f}h", "Estimated remaining effort", accent="#F59E0B", tag="TIME")
    with k4:
        render_kpi_card("Completed", str(len(plan["completed_tasks"])), "Skill-synced milestones", accent="#10B981", tag="DONE")

    tab_board, tab_schedule, tab_add = st.tabs(
        ["Prioritized Task Queue", "Weekly AI Schedule", "Add New Task"]
    )

    with tab_board:
        if plan["next_recommended_task"]:
            nt = plan["next_recommended_task"]
            st.success(
                f"**TaskGenie Recommends Doing First:** {nt['title']} — "
                f"Utility Score: **{nt['utility_score']}** · Quadrant: **{nt['eisenhower_quadrant']}** · Deadline: **{nt['deadline']}**"
            )

        for adj in plan["adjustments"]:
            if "overdue" in adj.lower() or "exceeds" in adj.lower() or "overflows" in adj.lower():
                st.warning(adj)
            else:
                st.info(adj)

        st.subheader(f"Prioritized Queue ({len(plan['ranked_tasks'])})")
        for idx, t in enumerate(plan["ranked_tasks"]):
            badge_var = "red" if t["is_overdue"] else "amber" if t["days_remaining"] <= 2 else "blue"
            accent = "#EF4444" if t["is_overdue"] else "#F59E0B" if t["days_remaining"] <= 2 else "#38BDF8"
            dl_label = f"OVERDUE ({abs(t['days_remaining'])}d)" if t["is_overdue"] else f"Due in {t['days_remaining']}d ({t['deadline']})"
            ub = t["utility_breakdown"]

            c1, c2 = st.columns([4.5, 1.3])
            with c1:
                st.markdown(
                    compact_html(
                        f"""
                        <div class="cs-card" style="border-left:4px solid {accent};padding:0.85rem 1.05rem;">
                            <div class="cs-card-title">
                                <span>#{idx + 1} {html.escape(t['title'])}</span>
                                <span style="color:{accent};font-family:JetBrains Mono,monospace;">Utility {t['utility_score']}</span>
                            </div>
                            <div style="margin-bottom:0.35rem;">
                                {render_badges([dl_label, t['category'], f"{t['estimated_hours']}h", t['eisenhower_quadrant']], badge_var)}
                            </div>
                            <div class="cs-muted">
                                Skill: {html.escape(t.get('related_skill') or 'General')} · Source: {html.escape(t.get('source_agent') or 'manual')} ·
                                Urgency {ub['urgency']}% · Importance {ub['importance']}% · GoalAlign {ub['goal_alignment']}% · Efficiency {ub['effort_efficiency']}%
                            </div>
                            <div class="cs-progress-track">
                                <div class="cs-progress-fill" style="width:{t['utility_score']}%;background:{accent};"></div>
                            </div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
            with c2:
                st.write("")
                st.write("")
                if st.button("Complete ✓", key=f"complete_task_{t['id']}", type="primary", use_container_width=True):
                    res = coordinator.task_genie.complete_task(t["id"], boost_related_skill=True)
                    coordinator.sync_after_progress_update(student_id, f"Completed task '{t['title']}'")
                    st.success(res["message"])
                    st.rerun()

        if plan["ranked_tasks"]:
            render_feedback_widget(
                coordinator.feedback_engine,
                student_id=student_id,
                agent_name=config.AGENT_TASK,
                target_type="task",
                target_label=plan["ranked_tasks"][0]["category"],
                key_prefix="task_ranking",
            )

        with st.expander(f"Completed Tasks ({len(plan['completed_tasks'])})"):
            if plan["completed_tasks"]:
                df_comp = pd.DataFrame(plan["completed_tasks"])[
                    ["title", "category", "related_skill", "deadline", "completed_at"]
                ]
                st.dataframe(df_comp, use_container_width=True, hide_index=True)
            else:
                st.caption("No completed tasks yet.")

    with tab_schedule:
        profile = coordinator.get_student_profile(student_id)
        st.caption(
            f"Constrained to **{profile['daily_study_hours']} hours/day** during **{profile['preferred_study_time']}** study window."
        )
        if st.button("Recompute & Log Weekly Schedule", type="primary"):
            plan = coordinator.task_genie.prioritize_and_schedule(student_id, log_action=True)
            st.success("Weekly schedule recomputed and logged to Agent Activity Monitor.")

        if plan["weekly_schedule"]:
            df_sched = pd.DataFrame(plan["weekly_schedule"])[
                ["day_name", "date", "time_slot", "task_title", "category", "allocated_hours", "utility_score", "deadline"]
            ]
            st.dataframe(df_sched, use_container_width=True, hide_index=True)
        else:
            st.info("No pending tasks to schedule.")

    with tab_add:
        with st.form("add_task_form"):
            t_title = st.text_input("Task Title", placeholder="e.g., Implement Logistic Regression from Scratch")
            t_desc = st.text_area("Description", placeholder="Details or acceptance criteria...")
            f1, f2, f3 = st.columns(3)
            with f1:
                t_cat = st.selectbox("Category", ["Career", "Academic", "Project", "Reading", "Interview"])
                t_prio = st.selectbox("Priority Label", ["Critical", "High", "Medium", "Low"], index=1)
            with f2:
                t_skill = st.text_input("Related Skill (optional)", placeholder="e.g., PyTorch, SQL, Docker")
                t_imp = st.slider("Importance (1-5)", min_value=1, max_value=5, value=4)
            with f3:
                t_hrs = st.number_input("Estimated Hours", min_value=0.5, max_value=20.0, value=2.0, step=0.5)
                t_dl = st.date_input("Deadline", value=datetime.now().date() + timedelta(days=3))

            submitted = st.form_submit_button("Add Task & Auto-Prioritize", type="primary")
            if submitted:
                if not t_title.strip():
                    st.error("Task title is required.")
                else:
                    coordinator.task_genie.add_task(
                        student_id=student_id,
                        title=t_title,
                        deadline=t_dl.isoformat(),
                        category=t_cat,
                        related_skill=t_skill,
                        priority_label=t_prio,
                        importance=t_imp,
                        estimated_hours=t_hrs,
                        description=t_desc,
                    )
                    coordinator.task_genie.prioritize_and_schedule(student_id, log_action=True)
                    st.success(f"Added task '{t_title}' and updated autonomous schedule!")
                    st.rerun()
