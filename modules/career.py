"""Page 2: AI Career Guidance powered by CareerPilot Agent."""

import plotly.graph_objects as go
import streamlit as st

from agents.central_coordinator import CentralCoordinator
import config
from modules.ui_components import (
    apply_plotly_theme,
    render_badges,
    render_feedback_widget,
    render_hero,
)


def render_career_guidance(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render AI Career Guidance page with Rule Engine + Decision Tree explanations."""
    render_hero(
        "AI Career Guidance — CareerPilot Agent",
        "Combines a Rule-Based Expert System, Decision Tree Classifier, and Weighted Skill Gap Reasoning.",
    )

    career_rows = coordinator.db.query_all("SELECT id, title FROM career_paths ORDER BY id ASC")
    career_titles = [r["title"] for r in career_rows]
    profile = coordinator.get_student_profile(student_id)
    current_target = profile.get("target_career_name") or career_titles[0]

    col_sel, col_btn = st.columns([3, 1.5])
    with col_sel:
        selected_career = st.selectbox(
            "Select Target Career Goal for Deep Gap Analysis",
            options=career_titles,
            index=career_titles.index(current_target) if current_target in career_titles else 0,
        )
    with col_btn:
        st.write("")
        st.write("")
        if st.button("Set as Active Goal", type="primary", use_container_width=True):
            chosen = next(r for r in career_rows if r["title"] == selected_career)
            coordinator.db.execute(
                """
                UPDATE student_profiles
                SET target_career_id = ?, target_career_name = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (chosen["id"], chosen["title"], student_id),
            )
            coordinator.sync_after_progress_update(student_id, f"Target career changed to {chosen['title']}")
            st.success(f"Active career goal updated to **{chosen['title']}**.")
            st.rerun()

    analysis = coordinator.career_pilot.analyze_career_paths(
        student_id, target_career_title=selected_career
    )
    recs = analysis["recommendations"]
    target = analysis["target_analysis"]

    # Bar chart comparing all career paths across the 3 AI sub-scores
    titles = [r["title"] for r in recs]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(name="Composite Score", x=titles, y=[r["composite_score"] for r in recs], marker_color="#38BDF8")
    )
    fig.add_trace(
        go.Bar(name="Skill Alignment", x=titles, y=[r["skill_match_score"] for r in recs], marker_color="#2563EB")
    )
    fig.add_trace(
        go.Bar(name="Expert Rules", x=titles, y=[r["expert_rule_score"] for r in recs], marker_color="#10B981")
    )
    fig.add_trace(
        go.Bar(name="Decision Tree Prob", x=titles, y=[r["decision_tree_prob"] for r in recs], marker_color="#6366F1")
    )
    fig.update_layout(barmode="group", xaxis_tickangle=-18)
    st.plotly_chart(apply_plotly_theme(fig, "Multi-Algorithm Career Path Ranking", height=350), use_container_width=True)

    # Target Career Deep Dive
    if target:
        st.subheader(f"Target Goal Deep Dive: {target['title']}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Composite Fit", f"{target['composite_score']}%")
        m2.metric("Skill Match", f"{target['skill_match_score']}%")
        m3.metric("Expert Rule Score", f"{target['expert_rule_score']}%")
        m4.metric("Decision Tree Prob", f"{target['decision_tree_prob']}%")

        st.write(target["description"])
        st.caption(
            f"Domain: {target['domain']} | Outlook: {target['growth_outlook']} | "
            f"Salary Range: {target['avg_salary_range']} | Level: {target['difficulty_level']}"
        )

        g1, g2 = st.columns(2)
        with g1:
            st.markdown("#### Matched Skills")
            if target["matched_skills"]:
                matched_labels = [
                    f"{m['skill_name']} ({m['current_proficiency']}/{m['required_proficiency']})"
                    for m in target["matched_skills"]
                ]
                st.markdown(render_badges(matched_labels, "green"), unsafe_allow_html=True)
            else:
                st.warning("No matching skills recorded yet. Add skills in User Profile or upload a resume.")

        with g2:
            st.markdown("#### Missing Skills (Priority Order)")
            if target["missing_skills"]:
                miss_labels = [
                    f"{m['skill_name']} ({'Core' if m['is_core'] else 'Optional'})"
                    for m in target["missing_skills"]
                ]
                st.markdown(render_badges(miss_labels, "amber"), unsafe_allow_html=True)
            else:
                st.success("All required skills for this career path are present!")

        with st.expander("Explainable AI (XAI): Expert Rules Fired & Decision Tree Path", expanded=True):
            st.markdown("**Rule-Based Expert System Trace:**")
            for rule in target["rules_fired"]:
                st.markdown(f"- {rule}")
            if target["decision_tree_path"]:
                st.markdown("**Decision Tree Split Path:**")
                for step in target["decision_tree_path"]:
                    st.markdown(f"- `{step}`")
            if target["certifications"]:
                st.markdown("**Recommended Certifications:**")
                st.markdown(render_badges(target["certifications"], "blue"), unsafe_allow_html=True)

        st.markdown("**Rate this CareerPilot recommendation (adapts future ranking):**")
        render_feedback_widget(
            coordinator.feedback_engine,
            student_id=student_id,
            agent_name=config.AGENT_CAREER,
            target_type="career",
            target_label=target["title"],
            key_prefix=f"career_{target['career_id']}",
        )
