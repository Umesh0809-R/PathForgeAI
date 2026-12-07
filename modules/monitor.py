"""Page 8: Agent Activity Monitor showing real Perception-Reasoning-Decision-Action logs."""

import pandas as pd
import plotly.express as px
import streamlit as st

from agents.central_coordinator import CentralCoordinator
from modules.ui_components import apply_plotly_theme, render_badges, render_hero


def render_agent_monitor(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render live execution logs from agent_activity_logs table."""
    render_hero(
        "Agent Activity Monitor — Transparent AI Trace",
        "Inspect Perception, Reasoning, Decision-Making, and Recommended Actions across all five agents.",
    )

    show_all_students = st.checkbox("Show logs across all student profiles", value=False)
    agent_options = [
        "All",
        "CentralCoordinator",
        "CareerPilot",
        "JobMatchAI",
        "LibraryBot",
        "TaskGenie",
    ]
    f1, f2 = st.columns([2.5, 1.5])
    with f1:
        selected_agent = st.selectbox("Filter by Agent", options=agent_options)
    with f2:
        limit = st.slider("Max Logs to Display", min_value=10, max_value=100, value=30, step=10)

    clauses = []
    params = []
    if not show_all_students:
        clauses.append("(student_id = ? OR student_id IS NULL)")
        params.append(student_id)
    if selected_agent != "All":
        clauses.append("agent_name = ?")
        params.append(selected_agent)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    logs = coordinator.db.query_all(
        f"SELECT * FROM agent_activity_logs {where_sql} ORDER BY id DESC LIMIT ?",
        tuple(params + [limit]),
    )

    if not logs:
        st.info("No agent activity logs recorded yet. Interact with any agent or run the Integrated Plan!")
        return

    df = pd.DataFrame(logs)
    c1, c2 = st.columns(2)
    with c1:
        counts = df["agent_name"].value_counts().reset_index()
        counts.columns = ["Agent", "Executions"]
        fig = px.bar(
            counts,
            x="Agent",
            y="Executions",
            color="Agent",
            color_discrete_sequence=["#38BDF8", "#2563EB", "#10B981", "#6366F1", "#F59E0B"],
        )
        st.plotly_chart(apply_plotly_theme(fig, "Agent Invocation Distribution", height=290), use_container_width=True)
    with c2:
        avg_lat = df.groupby("agent_name")["execution_ms"].mean().reset_index()
        avg_lat.columns = ["Agent", "Avg Execution (ms)"]
        fig2 = px.bar(
            avg_lat,
            x="Agent",
            y="Avg Execution (ms)",
            color="Agent",
            color_discrete_sequence=["#6366F1", "#38BDF8", "#2563EB", "#10B981", "#F59E0B"],
        )
        st.plotly_chart(apply_plotly_theme(fig2, "Average Reasoning Latency (ms)", height=290), use_container_width=True)

    st.subheader(f"Recent Agent Execution Traces ({len(logs)})")
    for log in logs[:15]:
        with st.expander(
            f"[{log['created_at']}] {log['agent_name']} — {log['decision_made'][:85]}",
            expanded=False,
        ):
            st.markdown(
                render_badges(
                    [
                        log["agent_name"],
                        f"Confidence {float(log['confidence_score'])*100:.0f}%",
                        f"{log['execution_ms']} ms",
                    ],
                    "blue",
                ),
                unsafe_allow_html=True,
            )
            st.markdown(f"**1. Perception (Input Received):** {log['input_received']}")
            st.markdown(f"**2. Reasoning (Analysis Performed):** {log['analysis_performed']}")
            st.markdown(f"**3. Decision Made:** {log['decision_made']}")
            st.markdown(f"**4. Recommended Action:** {log['recommended_action']}")

    st.subheader("Structured Log Table")
    st.dataframe(
        df[["id", "created_at", "agent_name", "input_received", "decision_made", "recommended_action", "confidence_score"]],
        use_container_width=True,
        hide_index=True,
    )
