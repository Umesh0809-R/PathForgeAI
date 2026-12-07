"""Page 4: Intelligent Job Matching powered by JobMatch AI."""

import plotly.graph_objects as go
import streamlit as st

import config
from agents.central_coordinator import CentralCoordinator
from modules.ui_components import (
    apply_plotly_theme,
    render_badges,
    render_feedback_widget,
    render_hero,
)


def render_job_matching(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render Intelligent Job Matching & Custom Job Description Analyzer."""
    render_hero(
        "Intelligent Job Matching — JobMatch AI Agent",
        "Calculates explainable compatibility using TF-IDF Cosine Similarity, Skill Coverage, and Fit Rules.",
    )

    latest_resume = coordinator.job_match.get_latest_resume(student_id)
    if latest_resume:
        st.info(
            f"Matching against latest uploaded resume: **{latest_resume['filename']}** "
            f"({len(latest_resume['extracted_skills'])} extracted skills) + profile skills."
        )
    else:
        st.warning(
            "No PDF resume uploaded yet — matching using your current Student Profile skills. "
            "Upload a resume in Resume Analyzer for deeper text similarity!"
        )

    tab_catalog, tab_custom = st.tabs(["Rank Database Job Openings", "Compare Against Custom Job Description"])

    with tab_catalog:
        if st.button("Run JobMatch AI Ranking Across All Openings", type="primary"):
            with st.spinner("Vectorizing documents with TF-IDF and computing cosine similarity..."):
                matches = coordinator.job_match.match_against_jobs(student_id, persist_results=True)
            st.session_state[f"job_matches_{student_id}"] = matches
            coordinator.sync_after_progress_update(student_id, "Ran JobMatch AI ranking")

        matches = st.session_state.get(f"job_matches_{student_id}")
        if matches is None:
            matches = coordinator.job_match.match_against_jobs(student_id, persist_results=False)

        if matches:
            fig = go.Figure()
            titles = [f"{m['title']} ({m['company']})" for m in matches[:8]]
            fig.add_trace(
                go.Bar(
                    name="Overall Compatibility %",
                    x=titles,
                    y=[m["overall_score"] for m in matches[:8]],
                    marker_color="#38BDF8",
                )
            )
            fig.add_trace(
                go.Bar(
                    name="TF-IDF Similarity %",
                    x=titles,
                    y=[m["tfidf_score"] for m in matches[:8]],
                    marker_color="#6366F1",
                )
            )
            fig.add_trace(
                go.Bar(
                    name="Skill Coverage %",
                    x=titles,
                    y=[m["skill_coverage_score"] for m in matches[:8]],
                    marker_color="#10B981",
                )
            )
            fig.update_layout(barmode="group", xaxis_tickangle=-20)
            st.plotly_chart(apply_plotly_theme(fig, "Job Compatibility Breakdown", height=340), use_container_width=True)

            for idx, m in enumerate(matches):
                verdict_color = (
                    "green"
                    if m["overall_score"] >= 75
                    else "blue"
                    if m["overall_score"] >= 55
                    else "amber"
                )
                with st.expander(
                    f"#{idx + 1} {m['title']} — {m['company']} | {m['overall_score']}% ({m['match_verdict']})",
                    expanded=(idx < 2),
                ):
                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Overall Match", f"{m['overall_score']}%")
                    c2.metric("TF-IDF Similarity", f"{m['tfidf_score']}%")
                    c3.metric("Required Skills", f"{m['skill_coverage_score']}%")
                    c4.metric("Exp/Edu Fit", f"{m['experience_education_score']}%")

                    st.markdown(f"**AI Match Explanation:** {m['explanation']}")
                    st.markdown(render_badges([m["match_verdict"], m["location"], m["salary_range"]], verdict_color), unsafe_allow_html=True)

                    col_m, col_g = st.columns(2)
                    with col_m:
                        st.markdown("**Matched Skills:**")
                        st.markdown(
                            render_badges(m["matched_skills"] or ["None"], "green"),
                            unsafe_allow_html=True,
                        )
                    with col_g:
                        st.markdown("**Missing Skills:**")
                        st.markdown(
                            render_badges(m["missing_skills"] or ["None"], "red" if m["missing_skills"] else "green"),
                            unsafe_allow_html=True,
                        )
                    render_feedback_widget(
                        coordinator.feedback_engine,
                        student_id=student_id,
                        agent_name=config.AGENT_JOB,
                        target_type="job",
                        target_label=m["title"],
                        key_prefix=f"job_{m['job_id']}_{idx}",
                    )

    with tab_custom:
        with st.form("custom_jd_form"):
            j_title = st.text_input("Job Title", placeholder="e.g., Junior Machine Learning Engineer")
            j_comp = st.text_input("Company Name", placeholder="e.g., DeepTech Labs")
            j_exp = st.number_input("Minimum Experience (Years)", min_value=0.0, max_value=15.0, value=0.5, step=0.5)
            j_desc = st.text_area(
                "Paste Full Job Description",
                height=180,
                placeholder="Paste job responsibilities, required skills (Python, PyTorch, SQL, Docker...), and qualifications...",
            )
            submitted = st.form_submit_button("Analyze Resume vs Custom Job Description", type="primary")

        if submitted:
            if not j_desc.strip():
                st.error("Please paste a job description to analyze.")
            else:
                res = coordinator.job_match.match_against_jobs(
                    student_id,
                    custom_jd={
                        "title": j_title or "Custom Role",
                        "company": j_comp or "Target Employer",
                        "min_experience_years": j_exp,
                        "description_text": j_desc,
                    },
                    persist_results=True,
                )
                if res:
                    m = res[0]
                    st.success(f"Match Score: **{m['overall_score']}% ({m['match_verdict']})**")
                    st.write(m["explanation"])
                    st.markdown("**Matched Skills:** " + render_badges(m["matched_skills"] or ["None"], "green"), unsafe_allow_html=True)
                    st.markdown("**Missing Skills:** " + render_badges(m["missing_skills"] or ["None"], "red"), unsafe_allow_html=True)
