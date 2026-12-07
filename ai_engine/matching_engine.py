"""Explainable Job & Resume Matching Engine using TF-IDF, Cosine Similarity, and Skill Extraction."""

from typing import Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

import config
from ai_engine.skill_extractor import SkillExtractor
from utils.helpers import normalize_skill_list, safe_json_loads
from utils.text_processor import preprocess_for_tfidf


class JobMatchingEngine:
    """Computes explainable compatibility scores between resumes/profiles and job descriptions."""

    EDUCATION_LEVELS = {
        "high school": 1,
        "diploma": 2,
        "undergraduate": 3,
        "bachelor": 3,
        "b.tech": 3,
        "b.e": 3,
        "b.sc": 3,
        "postgraduate": 4,
        "master": 4,
        "m.tech": 4,
        "m.sc": 4,
        "phd": 5,
    }

    def __init__(self):
        self.skill_extractor = SkillExtractor()

    def _edu_rank(self, text: str) -> int:
        lower = (text or "").lower()
        best = 3
        for key, rank in self.EDUCATION_LEVELS.items():
            if key in lower:
                best = max(best, rank)
        return best

    def match(
        self,
        candidate_text: str,
        candidate_skills: List[str],
        candidate_education: str,
        candidate_experience_years: float,
        job: Dict,
        feedback_delta: float = 0.0,
    ) -> Dict:
        """Compare candidate profile/resume against a job description and explain the match."""
        req_skills = safe_json_loads(job.get("required_skills"), [])
        pref_skills = safe_json_loads(job.get("preferred_skills"), [])

        # Extract additional skills directly from job description text if lists are sparse
        if not req_skills:
            req_skills = self.skill_extractor.extract_skill_names(job.get("description_text", ""))

        cand_skills_norm = normalize_skill_list(
            candidate_skills + self.skill_extractor.extract_skill_names(candidate_text)
        )
        cand_lower = {s.lower() for s in cand_skills_norm}

        matched_required = [s for s in req_skills if s.lower() in cand_lower]
        missing_required = [s for s in req_skills if s.lower() not in cand_lower]
        matched_preferred = [s for s in pref_skills if s.lower() in cand_lower]
        missing_preferred = [s for s in pref_skills if s.lower() not in cand_lower]

        req_coverage = len(matched_required) / max(1, len(req_skills))
        pref_coverage = len(matched_preferred) / max(1, len(pref_skills)) if pref_skills else req_coverage

        # TF-IDF Cosine Similarity on preprocessed documents
        cand_doc = f"{candidate_text} {' '.join(cand_skills_norm)}".strip()
        job_doc = (
            f"{job.get('title', '')} {job.get('description_text', '')} "
            f"{' '.join(req_skills)} {' '.join(pref_skills)}"
        ).strip()

        tfidf_sim = 0.0
        if cand_doc and job_doc:
            vectorizer = TfidfVectorizer(
                preprocessor=preprocess_for_tfidf,
                ngram_range=(1, 2),
                sublinear_tf=True,
            )
            try:
                matrix = vectorizer.fit_transform([cand_doc, job_doc])
                tfidf_sim = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
            except ValueError:
                tfidf_sim = 0.0

        # Experience & education fit
        min_exp = float(job.get("min_experience_years", 0.0) or 0.0)
        exp_fit = 1.0 if candidate_experience_years >= min_exp else max(0.3, candidate_experience_years / max(0.5, min_exp))
        edu_fit = 1.0 if self._edu_rank(candidate_education) >= self._edu_rank(job.get("required_education", "Bachelor")) else 0.6
        fit_score = 0.6 * exp_fit + 0.4 * edu_fit

        w = config.DEFAULT_JOB_MATCH_WEIGHTS
        raw_overall = (
            w["tfidf_similarity"] * tfidf_sim
            + w["required_skill_coverage"] * req_coverage
            + w["preferred_skill_coverage"] * pref_coverage
            + w["experience_education_fit"] * fit_score
        ) * 100.0 + feedback_delta

        overall_score = round(max(0.0, min(100.0, raw_overall)), 2)
        tfidf_pct = round(tfidf_sim * 100.0, 2)
        skill_cov_pct = round(req_coverage * 100.0, 2)

        if overall_score >= 75:
            verdict = "Strong Match"
        elif overall_score >= 55:
            verdict = "Moderate Match"
        elif overall_score >= 35:
            verdict = "Partial Match"
        else:
            verdict = "Low Match"

        explanation = self._build_explanation(
            job_title=job.get("title", "Target Role"),
            overall_score=overall_score,
            verdict=verdict,
            tfidf_pct=tfidf_pct,
            skill_cov_pct=skill_cov_pct,
            matched_required=matched_required,
            missing_required=missing_required,
            matched_preferred=matched_preferred,
            candidate_exp=candidate_experience_years,
            min_exp=min_exp,
        )

        return {
            "job_id": job.get("id"),
            "title": job.get("title"),
            "company": job.get("company"),
            "location": job.get("location", "Remote"),
            "job_type": job.get("job_type", "Full-Time"),
            "salary_range": job.get("salary_range", "Competitive"),
            "overall_score": overall_score,
            "tfidf_score": tfidf_pct,
            "skill_coverage_score": skill_cov_pct,
            "experience_education_score": round(fit_score * 100.0, 2),
            "matched_skills": normalize_skill_list(matched_required + matched_preferred),
            "missing_skills": normalize_skill_list(missing_required + missing_preferred),
            "missing_required_skills": missing_required,
            "missing_preferred_skills": missing_preferred,
            "match_verdict": verdict,
            "explanation": explanation,
        }

    @staticmethod
    def _build_explanation(
        job_title: str,
        overall_score: float,
        verdict: str,
        tfidf_pct: float,
        skill_cov_pct: float,
        matched_required: List[str],
        missing_required: List[str],
        matched_preferred: List[str],
        candidate_exp: float,
        min_exp: float,
    ) -> str:
        parts = [
            f"{verdict} ({overall_score:.1f}%) for {job_title}.",
            f"Required skill coverage is {skill_cov_pct:.1f}% and TF-IDF semantic alignment is {tfidf_pct:.1f}%.",
        ]
        if matched_required:
            parts.append(f"Strengths: matched core skills ({', '.join(matched_required)}).")
        if matched_preferred:
            parts.append(f"Bonus match on preferred skills ({', '.join(matched_preferred)}).")
        if missing_required:
            parts.append(f"Primary gaps to close: {', '.join(missing_required)}.")
        else:
            parts.append("All listed required technical skills are covered!")
        if candidate_exp < min_exp:
            parts.append(
                f"Experience note: posting asks for {min_exp:.1f} yrs (profile has {candidate_exp:.1f} yrs); strong projects can offset this."
            )
        return " ".join(parts)
