"""TaskGenie Agent: Autonomous Utility-Based Task Prioritization & Constraint Scheduling."""

from datetime import datetime, timedelta
import time
from typing import Any, Dict, List, Optional

import config
from agents.base_agent import BaseAgent
from ai_engine.decision_engine import TaskDecisionEngine
from ai_engine.skill_extractor import SkillExtractor
from database.db_connection import DatabaseManager


class TaskGenieAgent(BaseAgent):
    """Goal-based & Utility-based Autonomous Task Management Agent."""

    def __init__(self, db: DatabaseManager):
        super().__init__(config.AGENT_TASK, db)
        self.decision_engine = TaskDecisionEngine()
        self.skill_extractor = SkillExtractor()

    def get_tasks(self, student_id: int, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """Fetch student tasks from SQLite."""
        if status:
            return self.db.query_all(
                "SELECT * FROM tasks WHERE student_id = ? AND status = ? ORDER BY deadline ASC, id ASC",
                (student_id, status),
            )
        return self.db.query_all(
            "SELECT * FROM tasks WHERE student_id = ? ORDER BY status ASC, deadline ASC, id ASC",
            (student_id,),
        )

    def add_task(
        self,
        student_id: int,
        title: str,
        deadline: str,
        category: str = "Career",
        related_skill: str = "",
        priority_label: str = "Medium",
        importance: int = 3,
        estimated_hours: float = 2.0,
        description: str = "",
        source_agent: str = "manual",
    ) -> int:
        """Create a task and compute its initial utility score."""
        task_dict = {
            "title": title.strip(),
            "description": description.strip(),
            "category": category,
            "related_skill": related_skill.strip(),
            "priority_label": priority_label,
            "importance": max(1, min(5, int(importance))),
            "estimated_hours": max(0.5, float(estimated_hours)),
            "deadline": deadline,
            "status": "pending",
        }
        target_skills = self._get_target_career_skills(student_id)
        scored = self.decision_engine.compute_utility(task_dict, target_skills)

        task_id = self.db.execute(
            """
            INSERT INTO tasks (
                student_id, title, description, category, related_skill,
                priority_label, importance, estimated_hours, deadline,
                status, utility_score, source_agent
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """,
            (
                student_id,
                task_dict["title"],
                task_dict["description"],
                task_dict["category"],
                task_dict["related_skill"],
                task_dict["priority_label"],
                task_dict["importance"],
                task_dict["estimated_hours"],
                task_dict["deadline"],
                scored["utility_score"],
                source_agent,
            ),
        )
        return task_id

    def _get_target_career_skills(self, student_id: int) -> List[str]:
        profile = self.get_student_profile(student_id)
        cid = profile.get("target_career_id")
        if not cid:
            return []
        rows = self.db.query_all(
            "SELECT skill_name FROM career_skills WHERE career_id = ?", (cid,)
        )
        return [r["skill_name"] for r in rows]

    def prioritize_and_schedule(
        self,
        student_id: int,
        target_skills: Optional[List[str]] = None,
        persist_scores: bool = True,
        log_action: bool = True,
    ) -> Dict[str, Any]:
        """Rank pending tasks by utility, detect overdue items, and build 7-day constrained schedule."""
        t0 = time.perf_counter()
        profile = self.get_student_profile(student_id)
        all_tasks = self.get_tasks(student_id)
        pending = [t for t in all_tasks if t["status"] != "completed"]
        completed = [t for t in all_tasks if t["status"] == "completed"]

        career_skills = target_skills if target_skills is not None else self._get_target_career_skills(student_id)
        feedback_biases = self.feedback_engine.get_adjustments(
            student_id, self.agent_name, "task"
        )

        ranked = self.decision_engine.rank_tasks(
            pending,
            target_career_skills=career_skills,
            feedback_biases=feedback_biases,
        )
        schedule, adjustments = self.decision_engine.generate_weekly_schedule(
            ranked,
            daily_study_hours=float(profile.get("daily_study_hours", 3.0) or 3.0),
            preferred_time=profile.get("preferred_study_time", "Evening"),
        )

        if persist_scores:
            first_slot_by_task: Dict[int, Dict[str, str]] = {}
            for entry in schedule:
                tid = entry.get("task_id")
                if tid and tid not in first_slot_by_task:
                    first_slot_by_task[tid] = {
                        "date": entry["date"],
                        "slot": entry["time_slot"],
                    }
            for task in ranked:
                tid = task["id"]
                slot = first_slot_by_task.get(tid, {"date": "", "slot": ""})
                self.db.execute(
                    """
                    UPDATE tasks
                    SET utility_score = ?, scheduled_date = ?, scheduled_slot = ?
                    WHERE id = ?
                    """,
                    (task["utility_score"], slot["date"], slot["slot"], tid),
                )

        overdue_tasks = [t for t in ranked if t["is_overdue"]]
        next_task = ranked[0] if ranked else None

        if log_action:
            self.log_activity(
                student_id=student_id,
                input_received=(
                    f"PendingTasks={len(pending)}, DailyBudget={profile.get('daily_study_hours', 3.0)}h, "
                    f"Overdue={len(overdue_tasks)}"
                ),
                analysis_performed=(
                    "Applied Utility-Based Decision Scoring (Urgency + Importance + Goal Alignment + Effort) "
                    "and Constraint-Based 7-Day Scheduling."
                ),
                decision_made=(
                    f"Next priority task: '{next_task['title']}' (Utility={next_task['utility_score']})."
                    if next_task
                    else "All tasks completed; no pending backlog."
                ),
                recommended_action=(
                    adjustments[0]
                    if adjustments
                    else "Follow generated daily schedule blocks."
                ),
                confidence_score=0.94,
                start_time=t0,
                metadata={
                    "pending_count": len(pending),
                    "overdue_count": len(overdue_tasks),
                    "next_task": next_task["title"] if next_task else None,
                },
            )

        return {
            "ranked_tasks": ranked,
            "completed_tasks": completed,
            "overdue_tasks": overdue_tasks,
            "weekly_schedule": schedule,
            "adjustments": adjustments,
            "next_recommended_task": next_task,
        }

    def complete_task(self, task_id: int, boost_related_skill: bool = True) -> Dict[str, Any]:
        """Mark task completed and optionally add/upgrade its related skill in student profile."""
        task = self.db.query_one("SELECT * FROM tasks WHERE id = ?", (task_id,))
        if not task:
            return {"success": False, "message": "Task not found."}

        self.db.execute(
            """
            UPDATE tasks
            SET status = 'completed', completed_at = datetime('now')
            WHERE id = ?
            """,
            (task_id,),
        )

        skill_msg = ""
        rel_skill = (task.get("related_skill") or "").strip()
        if boost_related_skill and rel_skill:
            student_id = task["student_id"]
            existing = self.db.query_one(
                "SELECT * FROM skills WHERE student_id = ? AND LOWER(skill_name) = LOWER(?)",
                (student_id, rel_skill),
            )
            if existing:
                new_prof = min(5, int(existing["proficiency"]) + 1)
                if new_prof > int(existing["proficiency"]):
                    self.db.execute(
                        "UPDATE skills SET proficiency = ?, updated_at = datetime('now') WHERE id = ?",
                        (new_prof, existing["id"]),
                    )
                    skill_msg = f" Upgraded '{existing['skill_name']}' proficiency to {new_prof}/5."
            else:
                cat = self.skill_extractor.get_skill_category(rel_skill)
                self.db.execute(
                    """
                    INSERT INTO skills (student_id, skill_name, category, proficiency, source, verified)
                    VALUES (?, ?, ?, 2, 'task_completion', 1)
                    """,
                    (student_id, self.skill_extractor.canonicalize(rel_skill), cat),
                )
                skill_msg = f" Added '{rel_skill}' (level 2/5) to your skill profile."

        return {
            "success": True,
            "student_id": task["student_id"],
            "message": f"Completed '{task['title']}'!{skill_msg}",
        }

    def create_tasks_from_roadmap(
        self,
        student_id: int,
        missing_skills: List[str],
        recommended_books: Optional[List[Dict]] = None,
    ) -> List[int]:
        """Cross-agent step: turn missing skills & books into concrete scheduled learning tasks."""
        existing_titles = {
            t["title"].lower()
            for t in self.get_tasks(student_id)
            if t["status"] != "completed"
        }
        today = datetime.now().date()
        created_ids: List[int] = []

        for idx, skill in enumerate(missing_skills[:4]):
            title = f"Build Core Competency & Mini-Project in {skill}"
            if title.lower() in existing_titles:
                continue
            dl = (today + timedelta(days=3 + idx * 2)).isoformat()
            tid = self.add_task(
                student_id=student_id,
                title=title,
                deadline=dl,
                category="Career",
                related_skill=skill,
                priority_label="High" if idx < 2 else "Medium",
                importance=5 if idx < 2 else 4,
                estimated_hours=2.5,
                description=f"Auto-generated by Central AI Coordinator & CareerPilot to close '{skill}' gap.",
                source_agent="CentralCoordinator",
            )
            created_ids.append(tid)

        if recommended_books:
            top_book = recommended_books[0]
            read_title = f"Read Ch. 1-3: {top_book['title']}"
            if read_title.lower() not in existing_titles:
                covered = top_book.get("covered_target_skills") or top_book.get("skills") or []
                tid = self.add_task(
                    student_id=student_id,
                    title=read_title,
                    deadline=(today + timedelta(days=4)).isoformat(),
                    category="Reading",
                    related_skill=covered[0] if covered else "",
                    priority_label="High",
                    importance=4,
                    estimated_hours=2.0,
                    description=f"Recommended by LibraryBot ({top_book['reason']}).",
                    source_agent="LibraryBot",
                )
                created_ids.append(tid)

        return created_ids
