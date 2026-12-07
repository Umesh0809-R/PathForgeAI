"""Page 3: Resume Analyzer powered by PyPDF & JobMatch AI NLP Extraction."""

import pandas as pd
import streamlit as st

import config
from agents.central_coordinator import CentralCoordinator
from modules.ui_components import render_badges, render_hero
from utils.pdf_parser import generate_sample_resume_pdf


def render_resume_analyzer(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render PDF Resume Upload, Extraction & Skill Synchronization page."""
    render_hero(
        "Resume Analyzer — PyPDF & NLP Entity Extraction",
        "Upload a PDF resume to extract education, skills, experience, and projects into your profile.",
    )

    profile = coordinator.get_student_profile(student_id)

    up_col, sample_col = st.columns([3.5, 2.5])
    with up_col:
        uploaded_file = st.file_uploader(
            "Upload Resume (PDF format only)",
            type=["pdf"],
            help="Text-selectable PDF resumes are parsed using PyPDF.",
        )
        sync_skills = st.checkbox(
            "Automatically sync newly discovered skills into my Student Profile",
            value=True,
        )
        if uploaded_file is not None:
            if st.button("Analyze Uploaded PDF Resume", type="primary"):
                try:
                    with st.spinner("Extracting PDF text and running NLP entity recognition..."):
                        result = coordinator.job_match.parse_and_store_resume(
                            student_id=student_id,
                            filename=uploaded_file.name,
                            pdf_source=uploaded_file.getvalue(),
                            sync_skills_to_profile=sync_skills,
                        )
                    coordinator.sync_after_progress_update(
                        student_id, f"Analyzed resume {uploaded_file.name}"
                    )
                    st.success(
                        f"Parsed **{result['filename']}** ({result['page_count']} page(s), "
                        f"{result['word_count']} words). Extracted **{len(result['entities']['skills'])}** skills; "
                        f"added **{len(result['newly_added_skills'])}** new skills to profile."
                    )
                except ValueError as err:
                    st.error(f"PDF parsing error: {err}")

    with sample_col:
        st.markdown('<div class="cs-card"><div class="cs-card-title">Demo & Quick Test Resume</div>', unsafe_allow_html=True)
        st.caption(
            "Need a sample PDF resume for testing or viva demonstration? Generate one from your profile or download it."
        )
        sample_path = config.UPLOADS_DIR / f"sample_resume_{student_id}.pdf"
        if st.button("Generate & Analyze Demo PDF Resume", use_container_width=True):
            skills_list = [s["skill_name"] for s in coordinator.get_student_skills(student_id)]
            skills_str = ", ".join(skills_list + ["PyTorch", "Docker", "Machine Learning"])
            generate_sample_resume_pdf(
                output_path=sample_path,
                full_name=profile["full_name"],
                email=profile["email"],
                degree=f"{profile['degree']} ({profile['graduation_year']})",
                skills=skills_str,
            )
            result = coordinator.job_match.parse_and_store_resume(
                student_id=student_id,
                filename=sample_path.name,
                pdf_source=sample_path,
                sync_skills_to_profile=sync_skills,
            )
            coordinator.sync_after_progress_update(student_id, "Analyzed generated demo resume")
            st.success(
                f"Generated & parsed `{sample_path.name}` — extracted {len(result['entities']['skills'])} skills!"
            )
        if sample_path.exists():
            st.download_button(
                "Download Generated Sample PDF",
                data=sample_path.read_bytes(),
                file_name=sample_path.name,
                mime="application/pdf",
                use_container_width=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    # Display Latest Parsed Resume
    latest = coordinator.job_match.get_latest_resume(student_id)
    if latest:
        st.subheader(f"Latest Parsed Resume: {latest['filename']}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Word Count", latest["word_count"])
        c2.metric("Extracted Skills", len(latest["extracted_skills"]))
        c3.metric("Uploaded At", latest["uploaded_at"][:16])

        st.markdown("#### Extracted Skills")
        if latest["extracted_skills"]:
            st.markdown(render_badges(latest["extracted_skills"], "blue"), unsafe_allow_html=True)
        else:
            st.info("No canonical skills matched.")

        e1, e2, e3 = st.columns(3)
        with e1:
            st.markdown("#### Education")
            for item in latest["extracted_education"] or ["Not explicitly detected"]:
                st.markdown(f"- {item}")
        with e2:
            st.markdown("#### Experience")
            for item in latest["extracted_experience"] or ["Not explicitly detected"]:
                st.markdown(f"- {item}")
        with e3:
            st.markdown("#### Projects")
            for item in latest["extracted_projects"] or ["Not explicitly detected"]:
                st.markdown(f"- {item}")

        with st.expander("View Raw Extracted PDF Text"):
            st.text_area("Extracted Text", value=latest["raw_text"], height=220, disabled=True)
    else:
        st.info("No resume uploaded yet for this student. Upload a PDF or click 'Generate & Analyze Demo PDF Resume'.")

    # Upload History
    history = coordinator.db.query_all(
        "SELECT id, filename, word_count, uploaded_at FROM resumes WHERE student_id = ? ORDER BY id DESC",
        (student_id,),
    )
    if history:
        st.markdown("#### Resume Upload History")
        st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
