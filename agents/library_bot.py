"""LibraryBot Agent: Content-Based Book Recommendation, Skill-Gap Mapping & Borrow Tracking."""

from datetime import datetime, timedelta
import time
from typing import Any, Dict, List, Optional

import config
from agents.base_agent import BaseAgent
from ai_engine.recommendation_engine import BookRecommendationEngine
from database.db_connection import DatabaseManager
from utils.helpers import safe_json_loads


class LibraryBotAgent(BaseAgent):
    """TF-IDF & Skill-Based Intelligent Library Recommendation Agent."""

    def __init__(self, db: DatabaseManager):
        super().__init__(config.AGENT_LIBRARY, db)

    def _load_books_with_skills(self) -> List[Dict[str, Any]]:
        books = self.db.query_all("SELECT * FROM books ORDER BY rating DESC, title ASC")
        for book in books:
            rows = self.db.query_all(
                "SELECT skill_name FROM book_skills WHERE book_id = ? ORDER BY relevance_weight DESC",
                (book["id"],),
            )
            book["skills"] = [r["skill_name"] for r in rows]
        return books

    def search_books(
        self, query: str = "", category: str = "All", only_available: bool = False
    ) -> List[Dict[str, Any]]:
        """Search catalog by title, author, category, or linked skill."""
        books = self._load_books_with_skills()
        q = (query or "").strip().lower()
        results = []
        for book in books:
            if category != "All" and book["category"].lower() != category.lower():
                continue
            if only_available and int(book["available_copies"]) <= 0:
                continue
            if q:
                haystack = (
                    f"{book['title']} {book['author']} {book['category']} "
                    f"{' '.join(book['skills'])} {book['description']}"
                ).lower()
                if q not in haystack:
                    continue
            results.append(book)
        return results

    def recommend_books(
        self,
        student_id: int,
        missing_skills: Optional[List[str]] = None,
        query_text: str = "",
        career_goal: Optional[str] = None,
        only_available: bool = False,
        top_n: int = 6,
        log_action: bool = True,
    ) -> List[Dict[str, Any]]:
        """Recommend books using TF-IDF cosine similarity + missing skill matching + feedback."""
        t0 = time.perf_counter()
        profile = self.get_student_profile(student_id)
        interests = safe_json_loads(profile.get("interests"), [])
        goal = career_goal or profile.get("target_career_name", "")
        books = self._load_books_with_skills()

        if missing_skills is None:
            # Infer target career missing skills from DB if not explicitly provided
            target_career_id = profile.get("target_career_id")
            stu_skills = {s.lower() for s in self.get_student_skill_map(student_id).keys()}
            if target_career_id:
                c_skills = self.db.query_all(
                    "SELECT skill_name FROM career_skills WHERE career_id = ? ORDER BY importance_weight DESC",
                    (target_career_id,),
                )
                missing_skills = [
                    r["skill_name"] for r in c_skills if r["skill_name"].lower() not in stu_skills
                ]
            else:
                missing_skills = []

        feedback_adj = self.feedback_engine.get_adjustments(
            student_id, self.agent_name, "book"
        )
        engine = BookRecommendationEngine(books)
        recs = engine.recommend(
            target_skills=missing_skills,
            interests=interests,
            query_text=query_text,
            career_goal=goal,
            feedback_adjustments=feedback_adj,
            top_n=top_n,
            only_available=only_available,
        )

        if log_action and recs:
            top_book = recs[0]
            self.log_activity(
                student_id=student_id,
                input_received=(
                    f"Query='{query_text or 'Career-aligned'}', MissingSkills={missing_skills[:5]}"
                ),
                analysis_performed="Computed TF-IDF Cosine Similarity & Skill-to-Book Relevance Ranking.",
                decision_made=f"Top recommendation: '{top_book['title']}' (Match: {top_book['match_score']}%).",
                recommended_action=(
                    f"Borrow '{top_book['title']}' to learn {', '.join(top_book['covered_target_skills'] or top_book['skills'][:2])}."
                    if top_book["is_available"]
                    else f"'{top_book['title']}' is currently out of stock; borrow alternative '{top_book['alternatives'][0]['title']}'."
                    if top_book.get("alternatives")
                    else f"Reserve '{top_book['title']}'."
                ),
                confidence_score=min(1.0, top_book["match_score"] / 100.0),
                start_time=t0,
                metadata={"top_books": [b["title"] for b in recs[:3]]},
            )

        return recs

    def borrow_book(self, student_id: int, book_id: int, loan_days: int = 14) -> Dict[str, Any]:
        """Borrow a book if available, otherwise return content-similar available alternatives."""
        t0 = time.perf_counter()
        book = self.db.query_one("SELECT * FROM books WHERE id = ?", (book_id,))
        if not book:
            return {"success": False, "message": "Book not found.", "alternatives": []}

        already = self.db.query_one(
            """
            SELECT id FROM borrow_records
            WHERE student_id = ? AND book_id = ? AND status = 'borrowed'
            """,
            (student_id, book_id),
        )
        if already:
            return {
                "success": False,
                "message": f"You already have '{book['title']}' borrowed.",
                "alternatives": [],
            }

        if int(book["available_copies"]) <= 0:
            engine = BookRecommendationEngine(self._load_books_with_skills())
            alternatives = engine.find_alternatives(book_id, top_k=3)
            self.log_activity(
                student_id=student_id,
                input_received=f"Borrow request for '{book['title']}' (0 copies left)",
                analysis_performed="Checked inventory & ran TF-IDF cosine similarity for available substitutes.",
                decision_made="Book unavailable; generated alternative book suggestions.",
                recommended_action=(
                    f"Suggested alternative: '{alternatives[0]['title']}'."
                    if alternatives
                    else "Wait for copy return."
                ),
                confidence_score=0.90,
                start_time=t0,
            )
            return {
                "success": False,
                "message": f"'{book['title']}' currently has 0 copies available.",
                "alternatives": alternatives,
            }

        due_date = (datetime.now().date() + timedelta(days=loan_days)).isoformat()
        borrow_id = self.db.execute(
            """
            INSERT INTO borrow_records (student_id, book_id, due_date, status)
            VALUES (?, ?, ?, 'borrowed')
            """,
            (student_id, book_id, due_date),
        )
        self.db.execute(
            "UPDATE books SET available_copies = available_copies - 1 WHERE id = ?",
            (book_id,),
        )
        self.log_activity(
            student_id=student_id,
            input_received=f"Borrow book '{book['title']}'",
            analysis_performed="Verified availability and duplicate borrow constraints.",
            decision_made=f"Approved borrow record #{borrow_id} (due {due_date}).",
            recommended_action=f"Complete reading milestones for '{book['title']}' before {due_date}.",
            confidence_score=1.0,
            start_time=t0,
        )
        return {
            "success": True,
            "borrow_id": borrow_id,
            "due_date": due_date,
            "message": f"Successfully borrowed '{book['title']}'. Due on {due_date}.",
            "alternatives": [],
        }

    def return_book(self, borrow_id: int) -> Dict[str, Any]:
        """Mark a borrowed book as returned and increment available copies."""
        record = self.db.query_one(
            """
            SELECT br.*, b.title FROM borrow_records br
            JOIN books b ON br.book_id = b.id
            WHERE br.id = ?
            """,
            (borrow_id,),
        )
        if not record or record["status"] == "returned":
            return {"success": False, "message": "Active borrow record not found."}

        self.db.execute(
            """
            UPDATE borrow_records
            SET status = 'returned', returned_at = datetime('now')
            WHERE id = ?
            """,
            (borrow_id,),
        )
        self.db.execute(
            "UPDATE books SET available_copies = MIN(total_copies, available_copies + 1) WHERE id = ?",
            (record["book_id"],),
        )
        return {
            "success": True,
            "message": f"Returned '{record['title']}'. Library inventory updated.",
        }

    def get_borrow_history(self, student_id: int) -> List[Dict[str, Any]]:
        """Fetch active and past borrow records for a student."""
        return self.db.query_all(
            """
            SELECT br.*, b.title, b.author, b.category
            FROM borrow_records br
            JOIN books b ON br.book_id = b.id
            WHERE br.student_id = ?
            ORDER BY br.status ASC, br.borrowed_at DESC
            """,
            (student_id,),
        )
