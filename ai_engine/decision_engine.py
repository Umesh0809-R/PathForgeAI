"""Utility-based Decision Engine & Constraint-based Weekly Task Scheduler."""

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

import config
from utils.helpers import parse_date


class TaskDecisionEngine:
    """Computes task utility scores, ranks pending tasks, and generates constrained weekly schedules."""

    PRIORITY_MULTIPLIER = {
        "Critical": 1.0,
        "High": 0.80,
        "Medium": 0.55,
        "Low": 0.30,
    }

    STUDY_TIME_SLOTS = {
        "Morning": "07:30 - 10:30",
        "Afternoon": "13:30 - 16:30",
        "Evening": "18:30 - 21:30",
        "Night": "20:30 - 23:30",
    }

    def compute_utility(
        self,
        task: Dict,
        target_career_skills: Optional[List[str]] = None,
        feedback_bias: float = 0.0,
        reference_date: Optional[date] = None,
    ) -> Dict:
        """Compute utility score U(task) in [0, 100] with transparent breakdown."""
        today = reference_date or datetime.now().date()
        deadline_date = parse_date(task.get("deadline", today.isoformat()))
        days_remaining = (deadline_date - today).days

        # Urgency function: overdue tasks receive maximum urgency + overdue penalty boost
        if days_remaining < 0:
            urgency = min(1.0, 0.95 + min(5, abs(days_remaining)) * 0.01)
            is_overdue = True
        elif days_remaining == 0:
            urgency = 0.95
            is_overdue = False
        elif days_remaining <= 2:
            urgency = 0.85
            is_overdue = False
        elif days_remaining <= 7:
            urgency = max(0.35, 0.80 - (days_remaining - 2) * 0.08)
            is_overdue = False
        else:
            urgency = max(0.15, 0.35 - (days_remaining - 7) * 0.02)
            is_overdue = False

        importance_raw = int(task.get("importance", 3) or 3)
        prio_factor = self.PRIORITY_MULTIPLIER.get(task.get("priority_label", "Medium"), 0.55)
        importance = min(1.0, 0.65 * (importance_raw / 5.0) + 0.35 * prio_factor)

        target_set = {s.lower() for s in (target_career_skills or [])}
        rel_skill = (task.get("related_skill") or "").strip().lower()
        if rel_skill and rel_skill in target_set:
            goal_alignment = 1.0
        elif task.get("category") in ("Career", "Project", "Interview"):
            goal_alignment = 0.65
        else:
            goal_alignment = 0.45

        est_hours = max(0.5, float(task.get("estimated_hours", 2.0) or 2.0))
        # Quick wins / manageable blocks get slightly higher effort efficiency
        effort_efficiency = max(0.2, min(1.0, 2.5 / (est_hours + 1.0)))

        w = config.DEFAULT_TASK_WEIGHTS
        utility_0_1 = (
            w["urgency"] * urgency
            + w["importance"] * importance
            + w["goal_alignment"] * goal_alignment
            + w["effort_efficiency"] * effort_efficiency
        )
        utility_score = round(max(0.0, min(100.0, utility_0_1 * 100.0 + feedback_bias)), 2)

        if urgency >= 0.75 and importance >= 0.65:
            quadrant = "Do First (Urgent & Important)"
        elif importance >= 0.65:
            quadrant = "Schedule (Important, Not Urgent)"
        elif urgency >= 0.75:
            quadrant = "Fast-Track (Urgent)"
        else:
            quadrant = "Backlog / Batch"

        return {
            **task,
            "utility_score": utility_score,
            "days_remaining": days_remaining,
            "is_overdue": is_overdue,
            "eisenhower_quadrant": quadrant,
            "utility_breakdown": {
                "urgency": round(urgency * 100, 1),
                "importance": round(importance * 100, 1),
                "goal_alignment": round(goal_alignment * 100, 1),
                "effort_efficiency": round(effort_efficiency * 100, 1),
            },
        }

    def rank_tasks(
        self,
        tasks: List[Dict],
        target_career_skills: Optional[List[str]] = None,
        feedback_biases: Optional[Dict[str, float]] = None,
        reference_date: Optional[date] = None,
    ) -> List[Dict]:
        """Score and rank pending/in-progress tasks in descending order of utility."""
        biases = feedback_biases or {}
        scored = [
            self.compute_utility(
                t,
                target_career_skills=target_career_skills,
                feedback_bias=float(biases.get(t.get("category", ""), 0.0)),
                reference_date=reference_date,
            )
            for t in tasks
            if t.get("status") != "completed"
        ]
        scored.sort(key=lambda t: (-t["utility_score"], t["days_remaining"]))
        return scored

    def generate_weekly_schedule(
        self,
        ranked_tasks: List[Dict],
        daily_study_hours: float = 3.0,
        preferred_time: str = "Evening",
        start_date: Optional[date] = None,
    ) -> Tuple[List[Dict], List[str]]:
        """Allocate ranked tasks across a 7-day constrained schedule and generate adjustments."""
        today = start_date or datetime.now().date()
        daily_cap = max(1.0, float(daily_study_hours or 3.0))
        slot_window = self.STUDY_TIME_SLOTS.get(preferred_time, "18:30 - 21:30")

        days = [today + timedelta(days=offset) for offset in range(7)]
        remaining_cap = {d.isoformat(): daily_cap for d in days}

        schedule_entries: List[Dict] = []
        adjustments: List[str] = []

        overdue_tasks = [t for t in ranked_tasks if t.get("is_overdue")]
        if overdue_tasks:
            adjustments.append(
                f"Detected {len(overdue_tasks)} overdue task(s): '{overdue_tasks[0]['title']}' prioritized into Day 1 recovery slot."
            )

        unscheduled_hours = 0.0
        for task in ranked_tasks:
            hours_needed = max(0.5, float(task.get("estimated_hours", 1.5) or 1.5))
            allocated = False

            for d in days:
                d_iso = d.isoformat()
                avail = remaining_cap[d_iso]
                if avail >= 0.5:
                    chunk = round(min(hours_needed, avail), 1)
                    remaining_cap[d_iso] = round(avail - chunk, 2)
                    hours_needed = round(hours_needed - chunk, 2)
                    schedule_entries.append(
                        {
                            "date": d_iso,
                            "day_name": d.strftime("%A"),
                            "time_slot": slot_window,
                            "task_id": task.get("id"),
                            "task_title": task.get("title"),
                            "category": task.get("category"),
                            "related_skill": task.get("related_skill", ""),
                            "allocated_hours": chunk,
                            "utility_score": task.get("utility_score", 0.0),
                            "deadline": task.get("deadline"),
                            "is_overdue": task.get("is_overdue", False),
                        }
                    )
                    allocated = True
                    if hours_needed <= 0.0:
                        break

            if hours_needed > 0.0:
                unscheduled_hours += hours_needed
                if not allocated:
                    adjustments.append(
                        f"Capacity alert: '{task['title']}' ({hours_needed:.1f}h) overflows this week's {daily_cap * 7:.1f}h budget."
                    )

        total_weekly_demand = sum(float(t.get("estimated_hours", 1.5) or 1.5) for t in ranked_tasks)
        weekly_budget = daily_cap * 7.0
        if total_weekly_demand > weekly_budget:
            suggested_daily = round(min(8.0, total_weekly_demand / 7.0 + 0.3), 1)
            adjustments.append(
                f"Workload ({total_weekly_demand:.1f}h) exceeds weekly capacity ({weekly_budget:.1f}h) by {unscheduled_hours:.1f}h. "
                f"Recommendation: Increase daily study budget to {suggested_daily}h/day or defer low-utility tasks."
            )
        elif not adjustments:
            adjustments.append(
                f"Schedule balanced: {total_weekly_demand:.1f}h planned within your {weekly_budget:.1f}h weekly study budget."
            )

        return schedule_entries, adjustments
