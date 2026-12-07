"""JobMatch AI Agent: PDF Resume Parsing, NLP Skill Extraction & Explainable Job Matching."""

import json
import time
from typing import Any, Dict, List, Optional, Union

import config
from agents.base_agent import BaseAgent
from ai_engine.matching_engine import JobMatchingEngine
from ai_engine.skill_extractor import SkillExtractor
from database.db_connection import DatabaseManager
from utils.helpers import normalize_skill_list, safe_json_loads
from utils.pdf_parser import extract_text_from_pdf


class JobMatchAgent(BaseAgent):
    """NLP-powered Recruitment & Resume Matching Agent."""

    def __init__(self, db: DatabaseManager):
        super().__init__(config.AGENT_JOB, db)
        self.skill_extractor = SkillExtractor()
        self.matching_engine = JobMatchingEngine()

    def parse_and_store_resume(
        self,
        student_id: int,
        filename: str,
        pdf_source: Union[str, bytes, Any],
        sync_skills_to_profile: bool = True,
    ) -> Dict[str, Any]:
        """Extract text from PDF via pypdf, parse structured resume entities, and store in SQLite."""
        t0 = time.perf_counter()
        raw_text, page_count = extract_text_from_pdf(pdf_source)
        entities = self.skill_extractor.extract_resume_entities(raw_text)
        word_count = len(raw_text.split())

        resume_id = self.db.execute(
            """
            INSERT INTO resumes (
                student_id, filename, raw_text, extracted_skills,
                extracted_education, extracted_experience, extracted_projects, word_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                student_id,
                filename,
                raw_text,
                json.dumps(entities["skills"]),
                json.dumps(entities["education"]),
                json.dumps(entities["experience"]),
                json.dumps(entities["projects"]),
                word_count,
            ),
        )

        newly_added_skills = []
        if sync_skills_to_profile:
            existing_map = self.get_student_skill_map(student_id)
            for skill in entities["skills"]:
                if skill not in existing_map:
                    cat = self.skill_extractor.get_skill_category(skill)
                    self.db.execute(
                        """
                        INSERT OR IGNORE INTO skills (
                            student_id, skill_name, category, proficiency, source, verified
                        ) VALUES (?, ?, ?, ?, 'resume', 1)
                        """,
                        (student_id, skill, cat, 3),
                    )
                    newly_added_skills.append(skill)

        self.log_activity(
            student_id=student_id,
            input_received=f"Uploaded PDF resume '{filename}' ({page_count} page(s), {word_count} words)",
            analysis_performed="Extracted text with PyPDF and ran NLP entity & skill taxonomy extraction.",
            decision_made=f"Identified {len(entities['skills'])} canonical skills, {len(entities['projects'])} project lines.",
            recommended_action=(
                f"Synced {len(newly_added_skills)} new skill(s) to profile; run job matching to check compatibility."
                if newly_added_skills
                else "Compare extracted resume profile against target job descriptions."
            ),
            confidence_score=0.95,
            start_time=t0,
            metadata={"resume_id": resume_id, "extracted_skills": entities["skills"]},
        )

        return {
            "resume_id": resume_id,
            "filename": filename,
            "page_count": page_count,
            "word_count": word_count,
            "raw_text": raw_text,
            "entities": entities,
            "newly_added_skills": newly_added_skills,
        }

    def get_latest_resume(self, student_id: int) -> Optional[Dict[str, Any]]:
        """Fetch the most recently uploaded resume for a student."""
        row = self.db.query_one(
            "SELECT * FROM resumes WHERE student_id = ? ORDER BY uploaded_at DESC, id DESC LIMIT 1",
            (student_id,),
        )
        if not row:
            return None
        for col in ("extracted_skills", "extracted_education", "extracted_experience", "extracted_projects"):
            row[col] = safe_json_loads(row.get(col), [])
        return row

    def match_against_jobs(
        self,
        student_id: int,
        resume_id: Optional[int] = None,
        custom_jd: Optional[Dict[str, str]] = None,
        persist_results: bool = True,
    ) -> List[Dict[str, Any]]:
        """Rank job descriptions against student's resume or profile skills using TF-IDF & skill matching."""
        t0 = time.perf_counter()
        profile = self.get_student_profile(student_id)
        skill_map = self.get_student_skill_map(student_id)

        resume = None
        if resume_id is not None:
            resume = self.db.query_one(
                "SELECT * FROM resumes WHERE id = ? AND student_id = ?",
                (resume_id, student_id),
            )
            if resume:
                resume["extracted_skills"] = safe_json_loads(resume.get("extracted_skills"), [])
        else:
            resume = self.get_latest_resume(student_id)

        if resume:
            cand_text = resume["raw_text"]
            cand_skills = normalize_skill_list(list(skill_map.keys()) + resume["extracted_skills"])
            used_resume_id = resume["id"]
        else:
            cand_text = f"{profile.get('degree', '')} {profile.get('bio', '')} {' '.join(skill_map.keys())}"
            cand_skills = list(skill_map.keys())
            used_resume_id = None

        feedback_adj = self.feedback_engine.get_adjustments(student_id, self.agent_name, "job")

        jobs_to_score: List[Dict[str, Any]] = []
        if custom_jd and custom_jd.get("description_text", "").strip():
            extracted_req = self.skill_extractor.extract_skill_names(custom_jd["description_text"])
            custom_id = self.db.execute(
                """
                INSERT INTO job_descriptions (
                    title, company, location, job_type, min_experience_years,
                    required_education, description_text, required_skills, preferred_skills
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    custom_jd.get("title") or "Custom Target Role",
                    custom_jd.get("company") or "Target Company",
                    custom_jd.get("location") or "Remote",
                    custom_jd.get("job_type") or "Full-Time",
                    float(custom_jd.get("min_experience_years", 0.0) or 0.0),
                    custom_jd.get("required_education") or "Bachelor",
                    custom_jd["description_text"].strip(),
                    json.dumps(extracted_req),
                    json.dumps([]),
                ),
            )
            job_row = self.db.query_one("SELECT * FROM job_descriptions WHERE id = ?", (custom_id,))
            if job_row:
                jobs_to_score.append(job_row)
        else:
            jobs_to_score = self.db.query_all("SELECT * FROM job_descriptions ORDER BY id ASC")

        results = []
        for job in jobs_to_score:
            fb_delta = float(feedback_adj.get(job["title"], 0.0))
            match_res = self.matching_engine.match(
                candidate_text=cand_text,
                candidate_skills=cand_skills,
                candidate_education=f"{profile.get('education_level', '')} {profile.get('degree', '')}",
                candidate_experience_years=float(profile.get("experience_years", 0.0) or 0.0),
                job=job,
                feedback_delta=fb_delta,
            )
            results.append(match_res)

            if persist_results and job.get("id"):
                self.db.execute(
                    """
                    INSERT INTO job_matches (
                        student_id, resume_id, job_id, overall_score, tfidf_score,
                        skill_coverage_score, matched_skills, missing_skills,
                        match_verdict, explanation
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        student_id,
                        used_resume_id,
                        job["id"],
                        match_res["overall_score"],
                        match_res["tfidf_score"],
                        match_res["skill_coverage_score"],
                        json.dumps(match_res["matched_skills"]),
                        json.dumps(match_res["missing_skills"]),
                        match_res["match_verdict"],
                        match_res["explanation"],
                    ),
                )

        results.sort(key=lambda r: -r["overall_score"])
        top_job = results[0] if results else None

        if top_job:
            self.log_activity(
                student_id=student_id,
                input_received=(
                    f"Analyzed {'custom JD' if custom_jd else f'{len(jobs_to_score)} job postings'} "
                    f"using {'resume #' + str(used_resume_id) if used_resume_id else 'student profile skills'}"
                ),
                analysis_performed="Computed TF-IDF Cosine Similarity, Canonical Skill Coverage & Fit Scoring.",
                decision_made=f"Best match: {top_job['title']} at {top_job['company']} ({top_job['overall_score']}%).",
                recommended_action=(
                    f"Close missing skills ({', '.join(top_job['missing_required_skills'][:4])}) to raise match score."
                    if top_job["missing_required_skills"]
                    else f"Apply for {top_job['title']} — all core required skills matched."
                ),
                confidence_score=min(1.0, top_job["overall_score"] / 100.0),
                start_time=t0,
                metadata={"top_job": top_job["title"], "score": top_job["overall_score"]},
            )

        return results

    def extract_industry_gaps_for_career(
        self, student_id: int, target_career_title: str
    ) -> Dict[str, Any]:
        """Cross-agent helper: inspect jobs relevant to target career and aggregate missing industry skills."""
        all_matches = self.match_against_jobs(student_id, persist_results=False)
        keywords = [w.lower() for w in target_career_title.split() if len(w) > 2]

        relevant = [
            m
            for m in all_matches
            if any(kw in m["title"].lower() for kw in keywords)
        ] or all_matches[:3]

        gap_freq: Dict[str, int] = {}
        for job_match in relevant:
            for skill in job_match.get("missing_skills", []):
                gap_freq[skill] = gap_freq.get(skill, 0) + 1

        ranked_gaps = [
            skill for skill, _ in sorted(gap_freq.items(), key=lambda x: (-x[1], x[0]))
        ]
        avg_match = round(
            sum(m["overall_score"] for m in relevant) / max(1, len(relevant)), 2
        )
        return {
            "relevant_jobs": relevant[:3],
            "industry_missing_skills": ranked_gaps,
            "avg_relevant_match": avg_match,
        }
