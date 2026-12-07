"""CareerPilot Agent: Intelligent Career Guidance, Skill Gap Analysis & Roadmap Generation."""

import json
import time
from typing import Any, Dict, List, Optional

import config
from agents.base_agent import BaseAgent
from ai_engine.recommendation_engine import CareerRecommendationEngine
from database.db_connection import DatabaseManager
from utils.helpers import safe_json_loads


class CareerPilotAgent(BaseAgent):
    """Goal-based & Rule+ML Career Guidance Agent."""

    def __init__(self, db: DatabaseManager):
        super().__init__(config.AGENT_CAREER, db)

    def _load_career_catalog(self) -> List[Dict[str, Any]]:
        careers = self.db.query_all("SELECT * FROM career_paths ORDER BY id ASC")
        for career in careers:
            career["skills"] = self.db.query_all(
                """
                SELECT skill_name, importance_weight, required_proficiency, is_core
                FROM career_skills
                WHERE career_id = ?
                ORDER BY importance_weight DESC
                """,
                (career["id"],),
            )
        return careers

    def analyze_career_paths(
        self,
        student_id: int,
        target_career_title: Optional[str] = None,
        log_action: bool = True,
    ) -> Dict[str, Any]:
        """Perceive profile/skills, run Rule Engine + Decision Tree, and identify gaps."""
        t0 = time.perf_counter()
        profile = self.get_student_profile(student_id)
        skill_map = self.get_student_skill_map(student_id)
        catalog = self._load_career_catalog()

        feedback_adj = self.feedback_engine.get_adjustments(
            student_id, self.agent_name, "career"
        )
        engine = CareerRecommendationEngine(catalog)
        recommendations = engine.recommend_careers(profile, skill_map, feedback_adj)

        chosen_title = target_career_title or profile.get("target_career_name")
        target_analysis = None
        if chosen_title:
            target_analysis = next(
                (r for r in recommendations if r["title"].lower() == chosen_title.lower()),
                None,
            )
        if target_analysis is None and recommendations:
            target_analysis = recommendations[0]

        top_rec = recommendations[0] if recommendations else None
        missing_names = [m["skill_name"] for m in (target_analysis["missing_skills"] if target_analysis else [])]

        if log_action and top_rec:
            self.log_activity(
                student_id=student_id,
                input_received=(
                    f"Skills={len(skill_map)}, Education={profile.get('education_level')}, "
                    f"Target={chosen_title or 'Auto-detect'}"
                ),
                analysis_performed=(
                    "Executed Rule-Based Expert System, DecisionTreeClassifier, and Weighted Skill Gap Analysis."
                ),
                decision_made=(
                    f"Top career fit: {top_rec['title']} ({top_rec['composite_score']}%). "
                    f"Target '{target_analysis['title']}' readiness: {target_analysis['composite_score']}%."
                ),
                recommended_action=(
                    f"Acquire priority missing skills: {', '.join(missing_names[:4])}"
                    if missing_names
                    else f"Target skills satisfied; focus on certifications and job applications for {target_analysis['title']}."
                ),
                confidence_score=min(1.0, top_rec["composite_score"] / 100.0),
                start_time=t0,
                metadata={
                    "top_career": top_rec["title"],
                    "target_career": target_analysis["title"],
                    "missing_skills": missing_names,
                },
            )

        return {
            "profile": profile,
            "current_skills": skill_map,
            "recommendations": recommendations,
            "target_analysis": target_analysis,
            "missing_skill_names": missing_names,
        }

    def generate_and_save_roadmap(
        self,
        student_id: int,
        career_title: Optional[str] = None,
        recommended_books: Optional[List[Dict]] = None,
    ) -> List[Dict[str, Any]]:
        """Build a 3-phase goal-oriented learning roadmap and persist it to SQLite."""
        t0 = time.perf_counter()
        analysis = self.analyze_career_paths(
            student_id, target_career_title=career_title, log_action=False
        )
        target = analysis["target_analysis"]
        if not target:
            return []

        career_id = target["career_id"]
        missing = target["missing_skills"]
        needs_level_up = [m["skill_name"] for m in target["matched_skills"] if m["needs_level_up"]]

        core_missing = [m["skill_name"] for m in missing if m["is_core"]]
        optional_missing = [m["skill_name"] for m in missing if not m["is_core"]]

        book_titles = [b["title"] for b in (recommended_books or [])[:3]]
        certs = target.get("certifications", [])

        phases = [
            {
                "phase_number": 1,
                "phase_title": f"Phase 1: Core Foundations for {target['title']}",
                "target_skills": core_missing[:3] or needs_level_up[:3] or [s["skill_name"] for s in target["matched_skills"][:2]],
                "recommended_resources": book_titles[:2] or ["Core Textbook & Official Documentation"],
                "estimated_weeks": 3,
                "status": "in_progress" if (core_missing or needs_level_up) else "completed",
                "completion_pct": 100.0 if not core_missing and not needs_level_up else 25.0,
            },
            {
                "phase_number": 2,
                "phase_title": f"Phase 2: Applied Frameworks, Tooling & Projects",
                "target_skills": (core_missing[3:] + optional_missing[:2]) or needs_level_up[2:4] or ["Portfolio Capstone Project"],
                "recommended_resources": book_titles[1:3] or ["Hands-On Capstone Project & GitHub Portfolio"],
                "estimated_weeks": 4,
                "status": "pending",
                "completion_pct": 0.0,
            },
            {
                "phase_number": 3,
                "phase_title": f"Phase 3: Industry Readiness & Certifications",
                "target_skills": optional_missing[2:] + ["System Design", "Interview Readiness"],
                "recommended_resources": certs[:2] or ["Mock Technical Interviews & Resume Optimization"],
                "estimated_weeks": 3,
                "status": "pending",
                "completion_pct": 0.0,
            },
        ]

        # Replace existing roadmap for this student + career cleanly
        self.db.execute(
            "DELETE FROM learning_roadmaps WHERE student_id = ? AND career_id = ?",
            (student_id, career_id),
        )

        saved_phases = []
        for p in phases:
            row_id = self.db.execute(
                """
                INSERT INTO learning_roadmaps (
                    student_id, career_id, phase_number, phase_title,
                    target_skills, recommended_resources, estimated_weeks,
                    status, completion_pct
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_id,
                    career_id,
                    p["phase_number"],
                    p["phase_title"],
                    json.dumps(p["target_skills"]),
                    json.dumps(p["recommended_resources"]),
                    p["estimated_weeks"],
                    p["status"],
                    p["completion_pct"],
                ),
            )
            saved_phases.append({**p, "id": row_id, "career_id": career_id})

        self.log_activity(
            student_id=student_id,
            input_received=f"Generate roadmap for '{target['title']}'",
            analysis_performed=f"Mapped {len(missing)} missing skills and {len(certs)} certifications into 3 structured phases.",
            decision_made=f"Constructed 10-week career roadmap for {target['title']}.",
            recommended_action=f"Begin {phases[0]['phase_title']} focusing on {', '.join(phases[0]['target_skills'])}.",
            confidence_score=0.92,
            start_time=t0,
        )
        return saved_phases

    def get_saved_roadmap(self, student_id: int, career_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """Retrieve persisted learning roadmap phases for the student."""
        if career_id is None:
            profile = self.get_student_profile(student_id)
            career_id = profile.get("target_career_id")
        if not career_id:
            return []
        rows = self.db.query_all(
            """
            SELECT lr.*, cp.title AS career_title
            FROM learning_roadmaps lr
            JOIN career_paths cp ON lr.career_id = cp.id
            WHERE lr.student_id = ? AND lr.career_id = ?
            ORDER BY lr.phase_number ASC
            """,
            (student_id, career_id),
        )
        for row in rows:
            row["target_skills"] = safe_json_loads(row.get("target_skills"), [])
            row["recommended_resources"] = safe_json_loads(row.get("recommended_resources"), [])
        return rows
