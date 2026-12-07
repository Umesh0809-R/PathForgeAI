"""Page 5: Smart Library powered by LibraryBot Agent."""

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


def render_smart_library(coordinator: CentralCoordinator, student_id: int) -> None:
    """Render Smart Library with Content-Based Recommendations, Search, Borrowing & Alternatives."""
    render_hero(
        title="Smart Library — LibraryBot Agent",
        subtitle="Content-based TF-IDF + Cosine Similarity book recommender mapped directly to your missing career skills.",
        eyebrow="INTELLIGENT LIBRARY & RESOURCES",
    )

    all_books = coordinator.library_bot.search_books()
    history = coordinator.library_bot.get_borrow_history(student_id)
    active_loans = [h for h in history if h["status"] == "borrowed"]
    available_count = sum(1 for b in all_books if int(b["available_copies"]) > 0)

    k1, k2, k3 = st.columns(3)
    with k1:
        render_kpi_card("Catalog Books", str(len(all_books)), "Curated technical titles", accent="#38BDF8", tag="CATALOG")
    with k2:
        render_kpi_card("Available Now", str(available_count), "Ready for immediate loan", accent="#10B981", tag="STOCK")
    with k3:
        render_kpi_card("Your Active Loans", str(len(active_loans)), "Tracked due dates", accent="#818CF8", tag="LOANS")

    tab_recs, tab_catalog, tab_borrowed = st.tabs(
        ["AI Skill-Gap Recommendations", "Search Full Catalog", "My Borrowed Books"]
    )

    with tab_recs:
        q_col, avail_col = st.columns([3.5, 1.5])
        with q_col:
            topic_query = st.text_input(
                "Topic, Skill, or Learning Goal (leave blank to auto-target your missing career skills)",
                placeholder="e.g., Deep Learning, PyTorch, SQL optimization, System Design...",
            )
        with avail_col:
            st.write("")
            only_avail = st.checkbox("Only available copies", value=False)

        recs = coordinator.library_bot.recommend_books(
            student_id=student_id,
            query_text=topic_query,
            only_available=only_avail,
            top_n=6,
            log_action=bool(topic_query),
        )

        for idx, book in enumerate(recs):
            avail_badge = "green" if book["is_available"] else "red"
            accent = "#10B981" if book["is_available"] else "#EF4444"
            avail_text = f"{book['available_copies']}/{book['total_copies']} copies available"

            st.markdown(
                compact_html(
                    f"""
                    <div class="cs-card" style="border-left:4px solid {accent};">
                        <div class="cs-card-title">
                            <span>{idx + 1}. {html.escape(book['title'])}</span>
                            <span class="cs-badge cs-badge-blue">{book['match_score']}% Match</span>
                        </div>
                        <div class="cs-muted" style="margin-bottom:0.45rem;">
                            by {html.escape(book['author'])} · {html.escape(book['category'])} · {html.escape(book['difficulty'])} · ★ {book['rating']}/5
                        </div>
                        <div>{render_badges([avail_text], avail_badge)}{render_badges(book['skills'], 'blue')}</div>
                        <div style="margin-top:0.5rem;font-size:0.88rem;color:#CBD5E1;">{html.escape(book['reason'])}</div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )
            if not book["is_available"] and book.get("alternatives"):
                alt_names = ", ".join(
                    f"{a['title']} ({a['similarity_pct']}% similar, {a['available_copies']} avail)"
                    for a in book["alternatives"]
                )
                st.warning(f"Out of stock — LibraryBot suggests alternative(s): {alt_names}")

            b_col, fb_col = st.columns([1.4, 5.6])
            with b_col:
                if st.button("Borrow Book", key=f"borrow_rec_{book['id']}_{idx}", type="primary", use_container_width=True):
                    res = coordinator.library_bot.borrow_book(student_id, book["id"])
                    if res["success"]:
                        st.success(res["message"])
                        st.rerun()
                    else:
                        st.error(res["message"])
                        if res["alternatives"]:
                            st.info(
                                "Available alternatives: "
                                + ", ".join(a["title"] for a in res["alternatives"])
                            )
            with fb_col:
                render_feedback_widget(
                    coordinator.feedback_engine,
                    student_id=student_id,
                    agent_name=config.AGENT_LIBRARY,
                    target_type="book",
                    target_label=book["title"],
                    key_prefix=f"book_{book['id']}_{idx}",
                )

    with tab_catalog:
        categories = ["All"] + sorted(
            {r["category"] for r in coordinator.db.query_all("SELECT DISTINCT category FROM books")}
        )
        s1, s2, s3 = st.columns([3, 1.8, 1.2])
        with s1:
            search_q = st.text_input("Search by Title, Author, or Skill", key="lib_search")
        with s2:
            cat_filter = st.selectbox("Category", options=categories)
        with s3:
            st.write("")
            avail_only_cat = st.checkbox("Available only", key="lib_cat_avail")

        books = coordinator.library_bot.search_books(
            query=search_q, category=cat_filter, only_available=avail_only_cat
        )
        st.caption(f"Showing {len(books)} book(s)")
        for book in books:
            b1, b2 = st.columns([4.5, 1.3])
            with b1:
                st.markdown(
                    f'<div class="cs-list-item" style="--item-accent:{"#10B981" if book["available_copies"] > 0 else "#EF4444"};">'
                    f'<b>{html.escape(book["title"])}</b> — <i>{html.escape(book["author"])}</i> '
                    f'<span class="cs-muted">({html.escape(book["category"])}, {html.escape(book["difficulty"])})</span><br>'
                    + render_badges(
                        [f"{book['available_copies']}/{book['total_copies']} avail"],
                        "green" if book["available_copies"] > 0 else "red",
                    )
                    + render_badges(book["skills"], "blue")
                    + "</div>",
                    unsafe_allow_html=True,
                )
            with b2:
                st.write("")
                if st.button("Borrow", key=f"borrow_cat_{book['id']}", use_container_width=True):
                    res = coordinator.library_bot.borrow_book(student_id, book["id"])
                    if res["success"]:
                        st.success(res["message"])
                        st.rerun()
                    else:
                        st.error(res["message"])
                        if res["alternatives"]:
                            st.info(
                                "Try alternative: "
                                + ", ".join(f"{a['title']} ({a['similarity_pct']}% similar)" for a in res["alternatives"])
                            )

    with tab_borrowed:
        returned = [h for h in history if h["status"] == "returned"]

        st.subheader(f"Active Borrowed Books ({len(active_loans)})")
        if active_loans:
            for rec in active_loans:
                r1, r2 = st.columns([4.5, 1.3])
                with r1:
                    st.markdown(
                        f'<div class="cs-list-item" style="--item-accent:#38BDF8;">'
                        f'<b>{html.escape(rec["title"])}</b> by {html.escape(rec["author"])}<br>'
                        f'<span class="cs-muted">Due: {rec["due_date"]} · Borrowed: {rec["borrowed_at"][:10]}</span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                with r2:
                    st.write("")
                    if st.button("Return Book", key=f"return_{rec['id']}", type="primary", use_container_width=True):
                        res = coordinator.library_bot.return_book(rec["id"])
                        if res["success"]:
                            st.success(res["message"])
                            st.rerun()
        else:
            st.info("You have no active borrowed books.")

        if returned:
            st.subheader("Return History")
            st.dataframe(
                pd.DataFrame(returned)[["title", "author", "category", "borrowed_at", "returned_at"]],
                use_container_width=True,
                hide_index=True,
            )
