"""Central AI Coordinator: Multi-Agent Orchestration, Intent Routing & Integrated Career Workflow."""

import time
from typing import Any, Dict, List, Optional

import config
from agents.base_agent import BaseAgent
from agents.career_pilot import CareerPilotAgent
from agents.job_match import JobMatchAgent
from agents.library_bot import LibraryBotAgent
from agents.task_genie import TaskGenieAgent
from ai_engine.intent_classifier import IntentClassifier
from database.db_connection import DatabaseManager
from utils.helpers import normalize_skill_list


class CentralCoordinator(BaseAgent):
    """Orchestrates CareerPilot, JobMatch AI, LibraryBot, and TaskGenie under one unified intelligence."""

    def __init__(self, db: DatabaseManager):
        super().__init__(config.AGENT_CENTRAL, db)
        self.career_pilot = CareerPilotAgent(db)
        self.job_match = JobMatchAgent(db)
        self.library_bot = LibraryBotAgent(db)
        self.task_genie = TaskGenieAgent(db)

        career_rows = db.query_all("SELECT title FROM career_paths ORDER BY id ASC")
        career_titles = [r["title"] for r in career_rows] if career_rows else None
        self.intent_classifier = IntentClassifier(career_titles=career_titles)

    def run_integrated_career_workflow(
        self,
        student_id: int,
        target_career_title: Optional[str] = None,
        create_tasks: bool = True,
    ) -> Dict[str, Any]:
        """Execute the 6-step cross-agent integrated career development workflow."""
        t0 = time.perf_counter()
        profile = self.get_student_profile(student_id)
        chosen_career = target_career_title or profile.get("target_career_name")

        # STEP 1: CareerPilot analyzes current skills & missing career skills
        career_result = self.career_pilot.analyze_career_paths(
            student_id, target_career_title=chosen_career
        )
        target_career = career_result["target_analysis"]
        target_title = target_career["title"] if target_career else (chosen_career or "Machine Learning Engineer")
        career_missing = career_result["missing_skill_names"]

        # Persist target career selection if changed
        if target_career and profile.get("target_career_id") != target_career["career_id"]:
            self.db.execute(
                """
                UPDATE student_profiles
                SET target_career_id = ?, target_career_name = ?, updated_at = datetime('now')
                WHERE id = ?
                """,
                (target_career["career_id"], target_title, student_id),
            )

        # STEP 2: JobMatch AI analyzes relevant industry job descriptions & skill gaps
        job_gap_result = self.job_match.extract_industry_gaps_for_career(
            student_id, target_title
        )
        industry_missing = job_gap_result["industry_missing_skills"]

        combined_missing = normalize_skill_list(career_missing + industry_missing)

        # STEP 3: LibraryBot recommends books & resources covering combined missing skills
        book_recs = self.library_bot.recommend_books(
            student_id,
            missing_skills=combined_missing,
            career_goal=target_title,
            top_n=5,
        )

        # Generate & save CareerPilot roadmap enriched with LibraryBot book selections
        roadmap_phases = self.career_pilot.generate_and_save_roadmap(
            student_id,
            career_title=target_title,
            recommended_books=book_recs,
        )

        # STEP 4: TaskGenie converts roadmap & gaps into prioritized tasks + weekly schedule
        created_task_ids: List[int] = []
        if create_tasks and combined_missing:
            created_task_ids = self.task_genie.create_tasks_from_roadmap(
                student_id, combined_missing, book_recs
            )

        task_plan = self.task_genie.prioritize_and_schedule(
            student_id, target_skills=combined_missing
        )

        # STEP 5: Central Coordinator combines results & updates progress snapshot
        readiness_score = self._compute_integrated_readiness(
            career_score=target_career["composite_score"] if target_career else 50.0,
            avg_job_match=job_gap_result["avg_relevant_match"],
            completed_tasks=len(task_plan["completed_tasks"]),
            total_tasks=len(task_plan["completed_tasks"]) + len(task_plan["ranked_tasks"]),
        )
        self.record_progress_snapshot(
            student_id=student_id,
            readiness_score=readiness_score,
            avg_job_match=job_gap_result["avg_relevant_match"],
            notes=f"Integrated workflow run for {target_title}",
        )

        next_action = self._decide_next_best_action(
            target_title=target_title,
            missing_skills=combined_missing,
            book_recs=book_recs,
            task_plan=task_plan,
        )

        self.log_activity(
            student_id=student_id,
            input_received=f"Integrated Multi-Agent Plan for target career: {target_title}",
            analysis_performed=(
                "Coordinated CareerPilot (Step 1), JobMatch AI (Step 2), "
                "LibraryBot (Step 3), and TaskGenie (Step 4) into unified profile plan."
            ),
            decision_made=(
                f"Readiness={readiness_score:.1f}%, CombinedGaps={len(combined_missing)}, "
                f"Books={len(book_recs)}, NewTasksCreated={len(created_task_ids)}."
            ),
            recommended_action=next_action,
            confidence_score=0.96,
            start_time=t0,
            metadata={
                "target_career": target_title,
                "readiness_score": readiness_score,
                "combined_missing": combined_missing,
                "created_task_ids": created_task_ids,
            },
        )

        return {
            "target_career": target_career,
            "career_recommendations": career_result["recommendations"],
            "combined_missing_skills": combined_missing,
            "industry_analysis": job_gap_result,
            "book_recommendations": book_recs,
            "roadmap_phases": roadmap_phases,
            "task_plan": task_plan,
            "created_task_ids": created_task_ids,
            "readiness_score": readiness_score,
            "next_best_action": next_action,
        }

    def handle_assistant_query(
        self,
        student_id: int,
        user_query: str,
        custom_jd_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Classify user intent, route to the proper agent(s), and return structured response."""
        t0 = time.perf_counter()
        nlu = self.intent_classifier.classify(user_query)
        intent = nlu["intent"]
        entities = nlu["entities"]
        target_career = entities.get("career")
        mentioned_skills = entities.get("skills", [])

        agents_invoked: List[str] = []
        payload: Dict[str, Any] = {}
        response_md = ""

        if intent == "career_guidance":
            agents_invoked = [config.AGENT_CAREER]
            res = self.career_pilot.analyze_career_paths(student_id, target_career_title=target_career)
            payload = res
            top3 = res["recommendations"][:3]
            lines = ["### CareerPilot Guidance Analysis\n"]
            for idx, rec in enumerate(top3, 1):
                lines.append(
                    f"**{idx}. {rec['title']}** — Match: **{rec['composite_score']}%** "
                    f"(Skills: {rec['skill_match_score']}%, Expert Rules: {rec['expert_rule_score']}%, "
                    f"Decision Tree: {rec['decision_tree_prob']}%)\n"
                    f"- Missing skills: {', '.join(m['skill_name'] for m in rec['missing_skills'][:4]) or 'None'}\n"
                    f"- Certifications: {', '.join(rec['certifications'][:2])}"
                )
            response_md = "\n".join(lines)

        elif intent == "skill_gap":
            agents_invoked = [config.AGENT_CAREER, config.AGENT_LIBRARY]
            res = self.career_pilot.analyze_career_paths(student_id, target_career_title=target_career)
            target = res["target_analysis"]
            missing = res["missing_skill_names"]
            books = self.library_bot.recommend_books(
                student_id, missing_skills=missing, career_goal=target["title"], top_n=3
            )
            payload = {"career": res, "books": books}
            lines = [f"### Skill Gap Analysis for **{target['title']}** ({target['composite_score']}% Ready)\n"]
            if missing:
                lines.append(f"**Missing Skills ({len(missing)}):** {', '.join(missing)}")
            else:
                lines.append("You already cover all required skills for this track!")
            if books:
                lines.append("\n**LibraryBot Recommended Resources to Close Gaps:**")
                for b in books:
                    avail = f"{b['available_copies']} available" if b["is_available"] else "Out of stock"
                    lines.append(f"- **{b['title']}** by {b['author']} ({avail}) — {b['reason']}")
            response_md = "\n".join(lines)

        elif intent == "book_recommendation":
            agents_invoked = [config.AGENT_LIBRARY]
            recs = self.library_bot.recommend_books(
                student_id,
                missing_skills=mentioned_skills if mentioned_skills else None,
                query_text=user_query,
                career_goal=target_career,
                top_n=5,
            )
            payload = {"books": recs}
            lines = ["### LibraryBot Content-Based Book Recommendations\n"]
            for idx, b in enumerate(recs, 1):
                status = f"Available ({b['available_copies']}/{b['total_copies']})" if b["is_available"] else "Unavailable"
                lines.append(
                    f"**{idx}. {b['title']}** by {b['author']} — Relevance: **{b['match_score']}%** | {status}\n"
                    f"- {b['reason']}"
                )
                if not b["is_available"] and b.get("alternatives"):
                    alt_str = ", ".join(f"{a['title']} ({a['similarity_pct']}% similar)" for a in b["alternatives"])
                    lines.append(f"- *Suggested Available Alternative(s):* {alt_str}")
            response_md = "\n".join(lines)

        elif intent == "job_matching":
            agents_invoked = [config.AGENT_JOB]
            custom_jd = (
                {"title": target_career or "Pasted Job Description", "company": "Custom Employer", "description_text": custom_jd_text}
                if custom_jd_text and custom_jd_text.strip()
                else None
            )
            matches = self.job_match.match_against_jobs(student_id, custom_jd=custom_jd)
            payload = {"matches": matches}
            lines = ["### JobMatch AI Compatibility Results\n"]
            for idx, m in enumerate(matches[:4], 1):
                lines.append(
                    f"**{idx}. {m['title']}** ({m['company']}) — **{m['overall_score']}% ({m['match_verdict']})**\n"
                    f"- TF-IDF Similarity: {m['tfidf_score']}% | Skill Coverage: {m['skill_coverage_score']}%\n"
                    f"- Explanation: {m['explanation']}"
                )
            response_md = "\n".join(lines)

        elif intent == "task_scheduling":
            agents_invoked = [config.AGENT_TASK]
            plan = self.task_genie.prioritize_and_schedule(student_id)
            payload = plan
            lines = ["### TaskGenie Autonomous Prioritization & Weekly Plan\n"]
            if plan["next_recommended_task"]:
                nt = plan["next_recommended_task"]
                lines.append(
                    f"**Recommended First Task:** {nt['title']} "
                    f"(Utility Score: **{nt['utility_score']}**, Deadline: {nt['deadline']}, Quadrant: {nt['eisenhower_quadrant']})"
                )
            if plan["adjustments"]:
                lines.append("\n**Schedule Insights & Adjustments:**")
                for adj in plan["adjustments"]:
                    lines.append(f"- {adj}")
            if plan["weekly_schedule"]:
                lines.append("\n**Upcoming Weekly Schedule Blocks:**")
                for item in plan["weekly_schedule"][:7]:
                    lines.append(
                        f"- **{item['day_name']} ({item['date']})** [{item['time_slot']}]: "
                        f"{item['task_title']} ({item['allocated_hours']}h)"
                    )
            response_md = "\n".join(lines)

        elif intent == "progress_summary":
            agents_invoked = [config.AGENT_CAREER, config.AGENT_JOB, config.AGENT_TASK]
            summary = self.get_student_dashboard_summary(student_id)
            payload = summary
            response_md = (
                f"### CareerSphere Progress Summary for **{summary['profile']['full_name']}**\n"
                f"- **Target Career:** {summary['target_career_name']}\n"
                f"- **Overall Career Readiness:** {summary['readiness_score']:.1f}%\n"
                f"- **Skills Verified/Tracked:** {summary['skills_count']}\n"
                f"- **Top/Avg Job Compatibility:** {summary['avg_job_match']:.1f}%\n"
                f"- **Tasks:** {summary['tasks_completed']} completed, {summary['tasks_pending']} pending "
                f"({summary['overdue_count']} overdue)\n"
                f"- **Books Borrowed:** {summary['books_borrowed_active']} active"
            )

        else:  # integrated_plan
            agents_invoked = [
                config.AGENT_CAREER,
                config.AGENT_JOB,
                config.AGENT_LIBRARY,
                config.AGENT_TASK,
            ]
            plan = self.run_integrated_career_workflow(
                student_id, target_career_title=target_career, create_tasks=False
            )
            payload = plan
            tc = plan["target_career"]
            lines = [
                f"### Integrated Multi-Agent Career Plan — **{tc['title']}**\n",
                f"- **Career Readiness Score:** {plan['readiness_score']:.1f}%",
                f"- **Combined Skill Gaps (CareerPilot + JobMatch AI):** {', '.join(plan['combined_missing_skills'][:6]) or 'None'}",
            ]
            if plan["book_recommendations"]:
                b0 = plan["book_recommendations"][0]
                lines.append(f"- **Top LibraryBot Resource:** *{b0['title']}* ({b0['match_score']}% match)")
            if plan["task_plan"]["next_recommended_task"]:
                t0_task = plan["task_plan"]["next_recommended_task"]
                lines.append(
                    f"- **TaskGenie Next Action:** {t0_task['title']} (Utility {t0_task['utility_score']}, due {t0_task['deadline']})"
                )
            lines.append(f"\n**Coordinator Synthesis:** {plan['next_best_action']}")
            response_md = "\n".join(lines)

        self.log_activity(
            student_id=student_id,
            input_received=f"Assistant Query: '{user_query}'",
            analysis_performed=f"Classified intent='{intent}' (confidence={nlu['confidence']}) via TF-IDF + LogisticRegression.",
            decision_made=f"Routed request to agent(s): {', '.join(agents_invoked)}.",
            recommended_action="Delivered personalized agent-backed answer to user.",
            confidence_score=nlu["confidence"],
            start_time=t0,
            metadata={"intent": intent, "entities": entities, "agents": agents_invoked},
        )

        return {
            "intent": intent,
            "confidence": nlu["confidence"],
            "entities": entities,
            "agents_invoked": agents_invoked,
            "response_markdown": response_md,
            "payload": payload,
        }

    def sync_after_progress_update(self, student_id: int, reason: str = "Profile or task updated") -> Dict[str, Any]:
        """Step 6: Re-evaluate readiness and refresh recommendations after task/skill changes."""
        career_res = self.career_pilot.analyze_career_paths(student_id, log_action=False)
        target = career_res["target_analysis"]
        task_plan = self.task_genie.prioritize_and_schedule(
            student_id, target_skills=career_res["missing_skill_names"], log_action=False
        )
        job_gaps = self.job_match.extract_industry_gaps_for_career(
            student_id, target["title"] if target else "Machine Learning Engineer"
        )
        readiness = self._compute_integrated_readiness(
            career_score=target["composite_score"] if target else 50.0,
            avg_job_match=job_gaps["avg_relevant_match"],
            completed_tasks=len(task_plan["completed_tasks"]),
            total_tasks=len(task_plan["completed_tasks"]) + len(task_plan["ranked_tasks"]),
        )
        self.record_progress_snapshot(
            student_id=student_id,
            readiness_score=readiness,
            avg_job_match=job_gaps["avg_relevant_match"],
            notes=reason,
        )
        self.log_activity(
            student_id=student_id,
            input_received=f"Progress sync event: {reason}",
            analysis_performed="Recalculated career readiness, job match baseline, and task utilities.",
            decision_made=f"Updated student readiness to {readiness:.1f}%.",
            recommended_action=(
                f"Next task: {task_plan['next_recommended_task']['title']}"
                if task_plan["next_recommended_task"]
                else "Review updated career roadmap."
            ),
            confidence_score=0.95,
        )
        return {"readiness_score": readiness, "career_analysis": career_res, "task_plan": task_plan}

    def record_progress_snapshot(
        self,
        student_id: int,
        readiness_score: float,
        avg_job_match: float,
        notes: str = "",
    ) -> int:
        """Persist a real DB progress snapshot for analytics charts."""
        skills_cnt = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM skills WHERE student_id = ?", (student_id,)
        )["cnt"]
        comp_cnt = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM tasks WHERE student_id = ? AND status = 'completed'",
            (student_id,),
        )["cnt"]
        pend_cnt = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM tasks WHERE student_id = ? AND status != 'completed'",
            (student_id,),
        )["cnt"]
        borrow_cnt = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM borrow_records WHERE student_id = ? AND status = 'borrowed'",
            (student_id,),
        )["cnt"]
        return self.db.execute(
            """
            INSERT INTO progress_records (
                student_id, readiness_score, skills_count, avg_job_match,
                tasks_completed, tasks_pending, books_borrowed, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                round(readiness_score, 2),
                skills_cnt,
                round(avg_job_match, 2),
                comp_cnt,
                pend_cnt,
                borrow_cnt,
                notes,
            ),
        )

    def get_student_dashboard_summary(self, student_id: int) -> Dict[str, Any]:
        """Aggregate live metrics from SQLite and agents for the Dashboard."""
        profile = self.get_student_profile(student_id)
        skills = self.get_student_skills(student_id)
        career_res = self.career_pilot.analyze_career_paths(student_id, log_action=False)
        target_career = career_res["target_analysis"]
        task_plan = self.task_genie.prioritize_and_schedule(
            student_id,
            target_skills=career_res["missing_skill_names"],
            persist_scores=True,
            log_action=False,
        )
        book_recs = self.library_bot.recommend_books(
            student_id,
            missing_skills=career_res["missing_skill_names"],
            career_goal=target_career["title"] if target_career else "",
            top_n=4,
            log_action=False,
        )

        # Latest persisted job matches or compute baseline without spamming logs
        recent_matches = self.db.query_all(
            """
            SELECT jm.*, jd.title, jd.company
            FROM job_matches jm
            JOIN job_descriptions jd ON jm.job_id = jd.id
            WHERE jm.student_id = ?
            ORDER BY jm.analyzed_at DESC, jm.overall_score DESC
            LIMIT 5
            """,
            (student_id,),
        )
        if recent_matches:
            avg_job_match = round(
                sum(float(m["overall_score"]) for m in recent_matches) / len(recent_matches), 1
            )
            best_job_match = max(float(m["overall_score"]) for m in recent_matches)
        else:
            job_gaps = self.job_match.extract_industry_gaps_for_career(
                student_id, target_career["title"] if target_career else "Machine Learning Engineer"
            )
            avg_job_match = job_gaps["avg_relevant_match"]
            best_job_match = (
                job_gaps["relevant_jobs"][0]["overall_score"]
                if job_gaps["relevant_jobs"]
                else avg_job_match
            )

        borrowed_active = self.db.query_one(
            "SELECT COUNT(*) AS cnt FROM borrow_records WHERE student_id = ? AND status = 'borrowed'",
            (student_id,),
        )["cnt"]

        completed_cnt = len(task_plan["completed_tasks"])
        pending_cnt = len(task_plan["ranked_tasks"])
        readiness = self._compute_integrated_readiness(
            career_score=target_career["composite_score"] if target_career else 50.0,
            avg_job_match=avg_job_match,
            completed_tasks=completed_cnt,
            total_tasks=completed_cnt + pending_cnt,
        )

        progress_history = self.db.query_all(
            """
            SELECT * FROM progress_records
            WHERE student_id = ?
            ORDER BY recorded_date ASC, id ASC
            """,
            (student_id,),
        )

        return {
            "profile": profile,
            "skills": skills,
            "skills_count": len(skills),
            "target_career_name": target_career["title"] if target_career else "Not Selected",
            "target_career": target_career,
            "career_recommendations": career_res["recommendations"],
            "recommended_books": book_recs,
            "ranked_tasks": task_plan["ranked_tasks"],
            "completed_tasks": task_plan["completed_tasks"],
            "tasks_completed": completed_cnt,
            "tasks_pending": pending_cnt,
            "overdue_count": len(task_plan["overdue_tasks"]),
            "best_job_match": round(best_job_match, 1),
            "avg_job_match": round(avg_job_match, 1),
            "books_borrowed_active": borrowed_active,
            "readiness_score": readiness,
            "progress_history": progress_history,
        }

    @staticmethod
    def _compute_integrated_readiness(
        career_score: float,
        avg_job_match: float,
        completed_tasks: int,
        total_tasks: int,
    ) -> float:
        task_ratio = (completed_tasks / total_tasks * 100.0) if total_tasks > 0 else 50.0
        readiness = 0.45 * career_score + 0.35 * avg_job_match + 0.20 * task_ratio
        return round(max(0.0, min(100.0, readiness)), 1)

    @staticmethod
    def _decide_next_best_action(
        target_title: str,
        missing_skills: List[str],
        book_recs: List[Dict],
        task_plan: Dict,
    ) -> str:
        if task_plan.get("overdue_tasks"):
            ot = task_plan["overdue_tasks"][0]
            return f"Clear overdue task '{ot['title']}' first, then focus on {missing_skills[0] if missing_skills else target_title}."
        if task_plan.get("next_recommended_task"):
            nt = task_plan["next_recommended_task"]
            book_hint = f" using '{book_recs[0]['title']}'" if book_recs else ""
            return f"Start '{nt['title']}' (Utility {nt['utility_score']}){book_hint}."
        if missing_skills:
            return f"Begin learning {missing_skills[0]} to raise your {target_title} compatibility."
        return f"Upload an updated resume and apply to top-ranked {target_title} roles."
