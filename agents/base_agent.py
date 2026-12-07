"""Base Agent abstraction implementing Perception, Logging, and Shared DB Context."""

import json
import time
from typing import Any, Dict, List, Optional

from ai_engine.feedback_engine import FeedbackEngine
from database.db_connection import DatabaseManager
from utils.helpers import get_logger


class BaseAgent:
    """Shared foundation for all CareerSphere AI intelligent agents."""

    def __init__(self, agent_name: str, db: DatabaseManager):
        self.agent_name = agent_name
        self.db = db
        self.feedback_engine = FeedbackEngine(db)
        self.logger = get_logger(agent_name)

    def get_student_profile(self, student_id: int) -> Dict[str, Any]:
        """Perceive student profile joined with user account metadata."""
        row = self.db.query_one(
            """
            SELECT sp.*, u.username, u.email, u.full_name
            FROM student_profiles sp
            JOIN users u ON sp.user_id = u.id
            WHERE sp.id = ?
            """,
            (student_id,),
        )
        if not row:
            raise ValueError(f"Student profile id={student_id} not found.")
        return row

    def get_student_skills(self, student_id: int) -> List[Dict[str, Any]]:
        """Perceive all skills and proficiencies for a student."""
        return self.db.query_all(
            "SELECT * FROM skills WHERE student_id = ? ORDER BY proficiency DESC, skill_name ASC",
            (student_id,),
        )

    def get_student_skill_map(self, student_id: int) -> Dict[str, int]:
        """Return {skill_name: proficiency} mapping for reasoning engines."""
        rows = self.get_student_skills(student_id)
        return {row["skill_name"]: int(row["proficiency"]) for row in rows}

    def log_activity(
        self,
        student_id: Optional[int],
        input_received: str,
        analysis_performed: str,
        decision_made: str,
        recommended_action: str,
        confidence_score: float = 1.0,
        start_time: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> int:
        """Persist structured Perception-Reasoning-Decision-Action trace to SQLite."""
        elapsed_ms = round((time.perf_counter() - start_time) * 1000.0, 2) if start_time else 0.0
        self.logger.info(
            "student=%s | decision=%s | action=%s",
            student_id,
            decision_made,
            recommended_action,
        )
        return self.db.execute(
            """
            INSERT INTO agent_activity_logs (
                student_id, agent_name, input_received, analysis_performed,
                decision_made, recommended_action, confidence_score,
                execution_ms, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                self.agent_name,
                input_received,
                analysis_performed,
                decision_made,
                recommended_action,
                round(float(confidence_score), 3),
                elapsed_ms,
                json.dumps(metadata or {}),
            ),
        )
