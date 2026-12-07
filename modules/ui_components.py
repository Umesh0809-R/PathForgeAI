"""Shared UI components, executive cards, badges, Plotly charts, and feedback controls."""

import html
from typing import Dict, List, Optional

import plotly.graph_objects as go
import streamlit as st

import config
from ai_engine.feedback_engine import FeedbackEngine


def apply_plotly_theme(fig: go.Figure, title: str = "", height: int = 330) -> go.Figure:
    """Apply consistent sleek dark-navy styling to Plotly figures."""
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=15, family="Plus Jakarta Sans, Inter, sans-serif", color="#F8FAFC"),
            x=0.02,
        ),
        paper_bgcolor="rgba(16, 27, 51, 0.92)",
        plot_bgcolor="rgba(9, 16, 32, 0.85)",
        font=dict(color="#E2E8F0", size=12, family="Inter, sans-serif"),
        height=height,
        margin=dict(l=30, r=22, t=50, b=30),
        legend=dict(
            bgcolor="rgba(12, 20, 38, 0.65)",
            bordercolor="rgba(56, 189, 248, 0.18)",
            borderwidth=1,
            font=dict(size=11),
        ),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor="#38BDF8", font_color="#F8FAFC"),
    )
    fig.update_xaxes(gridcolor="rgba(148, 163, 184, 0.12)", zerolinecolor="rgba(148, 163, 184, 0.2)")
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.12)", zerolinecolor="rgba(148, 163, 184, 0.2)")
    return fig


def _initials(name: str) -> str:
    parts = [p[0].upper() for p in (name or "CS").split() if p]
    return "".join(parts[:2]) or "CS"


def compact_html(raw: str) -> str:
    """Strip newline indentation so Streamlit Markdown never parses HTML as a code block."""
    return "".join(line.strip() for line in raw.splitlines())


def render_hero(
    title: str,
    subtitle: str,
    eyebrow: str = "CAREERSPHERE MULTI-AGENT PLATFORM",
    avatar_text: Optional[str] = None,
    right_label: str = "",
    right_value: str = "",
    readiness_ring_pct: Optional[float] = None,
) -> None:
    """Render a high-contrast executive hero banner with optional SVG circular readiness ring."""
    avatar_html = (
        f'<div class="cs-avatar">{html.escape(_initials(avatar_text))}</div>'
        if avatar_text
        else ""
    )
    right_html = ""
    if readiness_ring_pct is not None:
        pct = max(0.0, min(100.0, float(readiness_ring_pct)))
        radius = 24
        circumference = 2 * 3.14159 * radius
        dash = circumference * (pct / 100.0)
        right_html = compact_html(
            f"""
            <div class="cs-ring-wrap">
                <svg width="60" height="60" viewBox="0 0 60 60">
                    <circle cx="30" cy="30" r="{radius}" fill="none" stroke="rgba(148,163,184,0.2)" stroke-width="6"/>
                    <circle cx="30" cy="30" r="{radius}" fill="none" stroke="#38BDF8" stroke-width="6"
                        stroke-linecap="round" stroke-dasharray="{dash:.1f} {circumference:.1f}"
                        transform="rotate(-90 30 30)"/>
                    <text x="30" y="34" text-anchor="middle" fill="#F8FAFC" font-size="12" font-weight="700" font-family="JetBrains Mono, monospace">{pct:.0f}%</text>
                </svg>
                <div>
                    <div class="cs-hero-pill-label">{html.escape(right_label or 'Readiness')}</div>
                    <div class="cs-hero-pill-val">{html.escape(right_value or f'{pct:.1f}%')}</div>
                </div>
            </div>
            """
        )
    elif right_label and right_value:
        right_html = compact_html(
            f"""
            <div class="cs-ring-wrap">
                <div>
                    <div class="cs-hero-pill-label">{html.escape(right_label)}</div>
                    <div class="cs-hero-pill-val">{html.escape(right_value)}</div>
                </div>
            </div>
            """
        )
    st.markdown(
        compact_html(
            f"""
            <div class="cs-hero">
                <div class="cs-hero-left">
                    {avatar_html}
                    <div>
                        <div class="cs-hero-eyebrow">{html.escape(eyebrow)}</div>
                        <div class="cs-hero-title">{html.escape(title)}</div>
                        <div class="cs-hero-subtitle">{html.escape(subtitle)}</div>
                    </div>
                </div>
                {right_html}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_kpi_card(
    label: str,
    value: str,
    delta: str = "",
    accent: str = "#38BDF8",
    tag: str = "LIVE",
    progress_pct: Optional[float] = None,
) -> None:
    """Render a color-accented KPI metric card with optional bottom progress bar."""
    delta_html = f'<div class="cs-kpi-delta">{html.escape(delta)}</div>' if delta else ""
    bar_html = ""
    if progress_pct is not None:
        clamped = max(0.0, min(100.0, float(progress_pct)))
        bar_html = (
            f'<div class="cs-progress-track">'
            f'<div class="cs-progress-fill" style="width: {clamped:.1f}%;"></div>'
            f"</div>"
        )
    st.markdown(
        compact_html(
            f"""
            <div class="cs-kpi-card" style="--kpi-accent: {accent};">
                <div class="cs-kpi-top">
                    <div class="cs-kpi-label">{html.escape(label)}</div>
                    <div class="cs-kpi-icon">{html.escape(tag)}</div>
                </div>
                <div class="cs-kpi-value">{html.escape(value)}</div>
                {delta_html}
                {bar_html}
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_agent_mesh_strip(summary: Dict) -> None:
    """Render a 5-agent live status strip highlighting cross-agent collaboration."""
    top_career = (
        summary["career_recommendations"][0]["title"]
        if summary["career_recommendations"]
        else "Analyzing"
    )
    top_book = (
        summary["recommended_books"][0]["title"][:28] + "…"
        if summary["recommended_books"] and len(summary["recommended_books"][0]["title"]) > 28
        else (summary["recommended_books"][0]["title"] if summary["recommended_books"] else "Ready")
    )
    next_task = (
        summary["ranked_tasks"][0]["title"][:28] + "…"
        if summary["ranked_tasks"] and len(summary["ranked_tasks"][0]["title"]) > 28
        else (summary["ranked_tasks"][0]["title"] if summary["ranked_tasks"] else "All Done")
    )
    nodes = [
        ("Central Coordinator", f"Readiness {summary['readiness_score']:.1f}%"),
        ("CareerPilot", f"Top Fit: {top_career}"),
        ("JobMatch AI", f"Best Match: {summary['best_job_match']:.1f}%"),
        ("LibraryBot", f"Pick: {top_book}"),
        ("TaskGenie", f"Next: {next_task}"),
    ]
    cards = "".join(
        compact_html(
            f"""
            <div class="cs-agent-node">
                <div class="cs-agent-node-head">
                    <span>{html.escape(name)}</span>
                    <span class="cs-status-dot"></span>
                </div>
                <div class="cs-agent-node-role">{html.escape(status)}</div>
            </div>
            """
        )
        for name, status in nodes
    )
    st.markdown(f'<div class="cs-agent-strip">{cards}</div>', unsafe_allow_html=True)


def render_badges(items: List[str], variant: str = "blue") -> str:
    """Return HTML string for skill/tag pill badges."""
    cls = f"cs-badge cs-badge-{variant}"
    return "".join(f'<span class="{cls}">{html.escape(str(item))}</span>' for item in items)


def render_feedback_widget(
    feedback_engine: FeedbackEngine,
    student_id: int,
    agent_name: str,
    target_type: str,
    target_label: str,
    key_prefix: str,
) -> None:
    """Render thumbs up/down feedback buttons that adapt future agent scores."""
    c1, c2, _ = st.columns([1.4, 1.5, 5.0])
    with c1:
        if st.button("Helpful 👍", key=f"{key_prefix}_up", use_container_width=True):
            feedback_engine.record_feedback(
                student_id=student_id,
                agent_name=agent_name,
                target_type=target_type,
                target_label=target_label,
                helpful=True,
                rating=5,
                comment="Marked helpful in UI",
            )
            st.success(f"Feedback recorded for {agent_name}; future scoring updated.")
    with c2:
        if st.button("Not Relevant 👎", key=f"{key_prefix}_down", use_container_width=True):
            feedback_engine.record_feedback(
                student_id=student_id,
                agent_name=agent_name,
                target_type=target_type,
                target_label=target_label,
                helpful=False,
                rating=1,
                comment="Marked not relevant in UI",
            )
            st.info(f"Feedback recorded; {agent_name} will down-rank '{target_label}'.")


def build_readiness_gauge(score: float, target_career: str) -> go.Figure:
    """Plotly radial gauge for Career Readiness."""
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number+delta",
            value=score,
            delta={"reference": 70, "increasing": {"color": "#10B981"}, "decreasing": {"color": "#F59E0B"}},
            number={"suffix": "%", "font": {"size": 34, "color": "#38BDF8", "family": "JetBrains Mono"}},
            title={"text": f"Target Readiness: {target_career}", "font": {"size": 14, "color": "#E2E8F0"}},
            gauge={
                "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#64748B"},
                "bar": {"color": "#38BDF8", "thickness": 0.72},
                "bgcolor": "#091020",
                "borderwidth": 1,
                "bordercolor": "rgba(56, 189, 248, 0.25)",
                "steps": [
                    {"range": [0, 40], "color": "rgba(239, 68, 68, 0.18)"},
                    {"range": [40, 70], "color": "rgba(245, 158, 11, 0.18)"},
                    {"range": [70, 100], "color": "rgba(16, 185, 129, 0.20)"},
                ],
                "threshold": {"line": {"color": "#10B981", "width": 3}, "thickness": 0.8, "value": 75},
            },
        )
    )
    return apply_plotly_theme(fig, height=310)


def build_skill_gap_radar(target_career: Optional[Dict], student_skills: List[Dict]) -> go.Figure:
    """Plotly radar chart comparing student skill proficiency vs target career expectations."""
    if not target_career:
        return build_skills_distribution_chart(student_skills)

    stu_map = {s["skill_name"]: int(s["proficiency"]) for s in student_skills}
    combined_entries = []
    for m in target_career.get("matched_skills", []):
        combined_entries.append((m["skill_name"], m["current_proficiency"], m["required_proficiency"]))
    for m in target_career.get("missing_skills", []):
        combined_entries.append((m["skill_name"], stu_map.get(m["skill_name"], 0), m["required_proficiency"]))

    entries = combined_entries[:7]
    if len(entries) < 3:
        return build_skills_distribution_chart(student_skills)

    labels = [e[0] for e in entries]
    curr_vals = [e[1] for e in entries]
    req_vals = [e[2] for e in entries]

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=req_vals + [req_vals[0]],
            theta=labels + [labels[0]],
            fill="toself",
            name="Target Requirement",
            line=dict(color="#818CF8", width=2, dash="dot"),
            fillcolor="rgba(129, 140, 248, 0.14)",
        )
    )
    fig.add_trace(
        go.Scatterpolar(
            r=curr_vals + [curr_vals[0]],
            theta=labels + [labels[0]],
            fill="toself",
            name="Your Proficiency",
            line=dict(color="#38BDF8", width=2.5),
            fillcolor="rgba(56, 189, 248, 0.26)",
        )
    )
    fig.update_layout(
        polar=dict(
            bgcolor="rgba(9, 16, 32, 0.85)",
            radialaxis=dict(visible=True, range=[0, 5], tickfont=dict(size=10), gridcolor="rgba(148,163,184,0.18)"),
            angularaxis=dict(gridcolor="rgba(148,163,184,0.18)"),
        )
    )
    return apply_plotly_theme(fig, title=f"Skill Competency Radar ({target_career['title']})", height=310)


def build_skills_distribution_chart(skills: List[Dict]) -> go.Figure:
    """Plotly donut breakdown of student skills by category."""
    categories: Dict[str, int] = {}
    for s in skills:
        cat = s.get("category", "Technical")
        categories[cat] = categories.get(cat, 0) + 1

    if not categories:
        categories = {"No Skills Yet": 0}

    fig = go.Figure(
        data=[
            go.Pie(
                labels=list(categories.keys()),
                values=list(categories.values()),
                hole=0.58,
                marker=dict(
                    colors=["#38BDF8", "#2563EB", "#818CF8", "#10B981", "#F59E0B"],
                    line=dict(color="#060B16", width=2),
                ),
                textinfo="label+value",
            )
        ]
    )
    return apply_plotly_theme(fig, title="Skills Distribution by Category", height=310)


def build_task_completion_chart(ranked_tasks: List[Dict], completed_tasks: List[Dict]) -> go.Figure:
    """Plotly stacked breakdown of completed vs pending vs overdue tasks by category."""
    cats = sorted(
        {t.get("category", "Career") for t in (ranked_tasks + completed_tasks)}
        or {"Career"}
    )
    completed_counts = [sum(1 for t in completed_tasks if t.get("category") == c) for c in cats]
    pending_counts = [
        sum(1 for t in ranked_tasks if t.get("category") == c and not t.get("is_overdue"))
        for c in cats
    ]
    overdue_counts = [
        sum(1 for t in ranked_tasks if t.get("category") == c and t.get("is_overdue"))
        for c in cats
    ]

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Completed", x=cats, y=completed_counts, marker_color="#10B981"))
    fig.add_trace(go.Bar(name="Pending", x=cats, y=pending_counts, marker_color="#38BDF8"))
    fig.add_trace(go.Bar(name="Overdue", x=cats, y=overdue_counts, marker_color="#EF4444"))
    fig.update_layout(barmode="stack")
    return apply_plotly_theme(fig, title="Task Execution & Urgency by Category", height=310)


def build_learning_progress_chart(history: List[Dict]) -> go.Figure:
    """Plotly area + line chart of readiness & job match progression over time."""
    if not history:
        dates = ["Today"]
        readiness = [0.0]
        job_match = [0.0]
    else:
        dates = [row["recorded_date"] for row in history]
        readiness = [float(row["readiness_score"]) for row in history]
        job_match = [float(row["avg_job_match"]) for row in history]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=readiness,
            mode="lines+markers",
            name="Career Readiness %",
            line=dict(color="#38BDF8", width=3),
            fill="tozeroy",
            fillcolor="rgba(56, 189, 248, 0.14)",
            marker=dict(size=8, color="#38BDF8"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=job_match,
            mode="lines+markers",
            name="Avg Job Match %",
            line=dict(color="#10B981", width=2.5, dash="dot"),
            marker=dict(size=7, color="#10B981"),
        )
    )
    fig.update_yaxes(range=[0, 105])
    return apply_plotly_theme(fig, title="Learning & Career Readiness Trajectory", height=310)
