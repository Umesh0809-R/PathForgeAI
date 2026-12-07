"""Adaptive Feedback Engine updating agent personalization weights from user_feedback."""

from typing import Dict, List

from database.db_connection import DatabaseManager


class FeedbackEngine:
    """Stores user feedback and converts historical ratings into adaptive score adjustments."""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def record_feedback(
        self,
        student_id: int,
        agent_name: str,
        target_type: str,
        target_label: str,
        helpful: bool,
        rating: int = 5,
        target_id: str = "",
        comment: str = "",
    ) -> int:
        """Persist explicit user feedback to SQLite."""
        clamped_rating = max(1, min(5, int(rating)))
        return self.db.execute(
            """
            INSERT INTO user_feedback (
                student_id, agent_name, target_type, target_id,
                target_label, rating, helpful, comment
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                agent_name,
                target_type,
                str(target_id),
                target_label,
                clamped_rating,
                1 if helpful else 0,
                comment.strip(),
            ),
        )

    def get_adjustments(
        self, student_id: int, agent_name: str, target_type: str
    ) -> Dict[str, float]:
        """Compute bounded score deltas (-10 to +10) per target_label from historical feedback."""
        rows = self.db.query_all(
            """
            SELECT target_label, rating, helpful
            FROM user_feedback
            WHERE student_id = ? AND agent_name = ? AND target_type = ?
            """,
            (student_id, agent_name, target_type),
        )
        aggregates: Dict[str, List[float]] = {}
        for row in rows:
            label = (row.get("target_label") or "").strip()
            if not label:
                continue
            # Rating 3 is neutral (0), 5 is +4.0, 1 is -4.0; helpful boolean reinforces
            delta = (float(row["rating"]) - 3.0) * 2.0
            delta += 1.5 if int(row["helpful"]) == 1 else -1.5
            aggregates.setdefault(label, []).append(delta)

        adjustments: Dict[str, float] = {}
        for label, deltas in aggregates.items():
            mean_delta = sum(deltas) / len(deltas)
            # Bounded adaptive adjustment in [-10.0, +10.0]
            adjustments[label] = round(max(-10.0, min(10.0, mean_delta)), 2)
        return adjustments

    def get_feedback_summary(self, student_id: int) -> Dict:
        """Return summary statistics of feedback given by a student."""
        rows = self.db.query_all(
            """
            SELECT agent_name, COUNT(*) AS total,
                   SUM(CASE WHEN helpful = 1 THEN 1 ELSE 0 END) AS positive,
                   AVG(rating) AS avg_rating
            FROM user_feedback
            WHERE student_id = ?
            GROUP BY agent_name
            """,
            (student_id,),
        )
        return {
            "by_agent": rows,
            "total_feedback": sum(int(r["total"]) for r in rows),
        }
