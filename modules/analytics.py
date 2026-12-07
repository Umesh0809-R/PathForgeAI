"""Page 10: Progress Analytics backed by SQLite progress_records & feedback metrics."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from agents.central_coordinator import CentralCoordinator
from modules.ui_components import (
    apply_plotly_theme,
    build_learning_progress_chart,
    render_hero,
)


def render_progress_analytics(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render deep analytics on skills, task velocity, job match scores, and feedback adaptation."""
    render_hero(
        "Progress Analytics & AI Feedback Adaptation",
        "Visualizes real database trends across skills, task completion, job readiness, and adaptive user feedback.",
    )

    summary = coordinator.get_student_dashboard_summary(student_id)
    history = summary["progress_history"]

    if st.button("Capture New Progress Snapshot Now", type="primary"):
        coordinator.sync_after_progress_update(student_id, "Manual analytics snapshot")
        st.success("Captured live readiness snapshot into SQLite.")
        st.rerun()

    st.plotly_chart(build_learning_progress_chart(history), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        skills = summary["skills"]
        if skills:
            fig_sk = go.Figure(
                data=[
                    go.Bar(
                        x=[s["skill_name"] for s in skills],
                        y=[int(s["proficiency"]) for s in skills],
                        marker_color="#38BDF8",
                        text=[s["category"] for s in skills],
                    )
                ]
            )
            fig_sk.update_yaxes(range=[0, 5.5], title="Proficiency (1-5)")
            st.plotly_chart(apply_plotly_theme(fig_sk, "Skill Proficiency Profile", height=320), use_container_width=True)
        else:
            st.info("No skills added yet.")

    with c2:
        job_matches = coordinator.db.query_all(
            """
            SELECT jd.title, jm.overall_score, jm.tfidf_score, jm.skill_coverage_score
            FROM job_matches jm
            JOIN job_descriptions jd ON jm.job_id = jd.id
            WHERE jm.student_id = ?
            ORDER BY jm.id DESC
            LIMIT 8
            """,
            (student_id,),
        )
        if job_matches:
            fig_jm = go.Figure()
            fig_jm.add_trace(
                go.Bar(
                    name="Overall %",
                    x=[j["title"] for j in job_matches],
                    y=[j["overall_score"] for j in job_matches],
                    marker_color="#10B981",
                )
            )
            fig_jm.add_trace(
                go.Bar(
                    name="TF-IDF %",
                    x=[j["title"] for j in job_matches],
                    y=[j["tfidf_score"] for j in job_matches],
                    marker_color="#6366F1",
                )
            )
            fig_jm.update_layout(barmode="group", xaxis_tickangle=-18)
            st.plotly_chart(apply_plotly_theme(fig_jm, "Persisted Job Match Evaluations", height=320), use_container_width=True)
        else:
            st.info("Run JobMatch AI ranking to persist historical job match analytics.")

    st.subheader("Adaptive Feedback Loop Summary")
    fb = coordinator.feedback_engine.get_feedback_summary(student_id)
    if fb["by_agent"]:
        st.dataframe(pd.DataFrame(fb["by_agent"]), use_container_width=True, hide_index=True)
    else:
        st.caption("Rate recommendations using 'Helpful' / 'Not Relevant' buttons to observe adaptive learning weights.")

    if history:
        st.subheader("Database Progress Snapshots")
        st.dataframe(
            pd.DataFrame(history)[
                ["recorded_date", "readiness_score", "skills_count", "avg_job_match", "tasks_completed", "tasks_pending", "notes"]
            ],
            use_container_width=True,
            hide_index=True,
        )
