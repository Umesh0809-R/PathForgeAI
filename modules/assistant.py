"""Page 7: Central AI Assistant with Local Intent Classification & Multi-Agent Routing."""

import streamlit as st

from agents.central_coordinator import CentralCoordinator
import config
from modules.ui_components import render_badges, render_feedback_widget, render_hero

SUGGESTED_QUERIES = [
    "What career suits my current skills?",
    "What skills am I missing for a Data Scientist role?",
    "Recommend books for learning Deep Learning.",
    "Analyse my resume against this job description.",
    "Create a weekly learning schedule.",
    "Which task should I complete first?",
    "How can I improve my career readiness?",
]


def render_central_assistant(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render the interactive multi-agent Central AI Assistant page."""
    render_hero(
        "Central AI Assistant — Multi-Agent Coordinator",
        "Understands natural queries using local TF-IDF + Logistic Regression intent classification and routes to specialized agents.",
    )

    chat_key = f"assistant_history_{student_id}"
    if chat_key not in st.session_state:
        st.session_state[chat_key] = []

    st.markdown("**Quick Prompts (Click to Ask):**")
    cols = st.columns(4)
    selected_quick = None
    for idx, prompt in enumerate(SUGGESTED_QUERIES):
        with cols[idx % 4]:
            if st.button(prompt, key=f"qp_{idx}", use_container_width=True):
                selected_quick = prompt

    with st.expander("Optional: Attach Job Description Text for Resume Comparison"):
        attached_jd = st.text_area(
            "Job Description (used when asking to analyze resume against a JD)",
            height=120,
            key="assistant_jd_input",
            placeholder="Paste a job description here...",
        )

    user_input = st.chat_input("Ask CareerSphere AI anything about careers, skills, resumes, jobs, books, or tasks...")
    active_query = selected_quick or user_input

    if active_query:
        result = coordinator.handle_assistant_query(
            student_id=student_id,
            user_query=active_query,
            custom_jd_text=attached_jd,
        )
        st.session_state[chat_key].append({"query": active_query, "result": result})

    # Render conversation history (most recent at bottom, standard chat flow)
    if not st.session_state[chat_key]:
        st.info(
            "Ask a question above or click one of the quick prompts. Every query is classified locally, "
            "routed to the appropriate specialized agent(s), and logged to the Agent Activity Monitor."
        )

    for idx, turn in enumerate(st.session_state[chat_key]):
        with st.chat_message("user"):
            st.write(turn["query"])
        with st.chat_message("assistant"):
            res = turn["result"]
            st.markdown(
                render_badges(
                    [f"Intent: {res['intent']} ({res['confidence']*100:.0f}%)"]
                    + [f"Agent: {a}" for a in res["agents_invoked"]],
                    "blue",
                ),
                unsafe_allow_html=True,
            )
            st.markdown(res["response_markdown"])
            render_feedback_widget(
                coordinator.feedback_engine,
                student_id=student_id,
                agent_name=config.AGENT_CENTRAL,
                target_type="assistant",
                target_label=res["intent"],
                key_prefix=f"chat_fb_{student_id}_{idx}",
            )

    if st.session_state[chat_key]:
        if st.button("Clear Conversation History"):
            st.session_state[chat_key] = []
            st.rerun()
