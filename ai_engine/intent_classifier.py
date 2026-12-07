"""Local ML-based Intent Classifier & Entity Router for Central AI Assistant."""

import re
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from ai_engine.skill_extractor import SkillExtractor
from utils.text_processor import preprocess_for_tfidf

INTENT_TRAINING_SAMPLES: List[Tuple[str, str]] = [
    # career_guidance
    ("What career suits my current skills?", "career_guidance"),
    ("Recommend suitable career paths for me", "career_guidance"),
    ("Which job role fits my background and interests?", "career_guidance"),
    ("Suggest a career direction based on my profile", "career_guidance"),
    ("What careers match Python and SQL?", "career_guidance"),
    ("Guide me on choosing a career in technology", "career_guidance"),
    ("Which career track should I pursue after graduation?", "career_guidance"),
    ("Am I suited for Data Scientist or Machine Learning Engineer?", "career_guidance"),
    ("Evaluate my career compatibility and certifications", "career_guidance"),
    ("Best career options for my technical skills", "career_guidance"),
    # skill_gap
    ("What skills am I missing for a Data Scientist role?", "skill_gap"),
    ("Identify missing skills for Machine Learning Engineer", "skill_gap"),
    ("What do I need to learn to become an NLP Engineer?", "skill_gap"),
    ("Show my skill gaps for Cloud & DevOps Engineer", "skill_gap"),
    ("Which skills should I acquire next for my target career?", "skill_gap"),
    ("Compare my skills against Full Stack Software Engineer requirements", "skill_gap"),
    ("Generate a learning roadmap for Data Engineer", "skill_gap"),
    ("What certifications and skills am I lacking for Cybersecurity Analyst?", "skill_gap"),
    ("Missing skills analysis for my career goal", "skill_gap"),
    ("Build a skill gap roadmap for me", "skill_gap"),
    # book_recommendation
    ("Recommend books for learning Deep Learning", "book_recommendation"),
    ("Suggest library books to learn PyTorch and NLP", "book_recommendation"),
    ("Which books cover my missing skills?", "book_recommendation"),
    ("Find me textbooks on Machine Learning and Statistics", "book_recommendation"),
    ("What should I read to improve my SQL and data modeling?", "book_recommendation"),
    ("Are there available library books for Docker and Kubernetes?", "book_recommendation"),
    ("Book recommendations for Python and Scikit-Learn", "book_recommendation"),
    ("Suggest learning resources from the library", "book_recommendation"),
    ("Recommend alternative books if a book is borrowed", "book_recommendation"),
    ("Best books for Data Science preparation", "book_recommendation"),
    # job_matching
    ("Analyse my resume against this job description", "job_matching"),
    ("Compare my resume with available jobs", "job_matching"),
    ("Calculate my job compatibility score", "job_matching"),
    ("Which jobs match my resume best?", "job_matching"),
    ("Evaluate my resume fit for Junior Machine Learning Engineer", "job_matching"),
    ("Why is my resume a good or poor match for this job?", "job_matching"),
    ("Score my CV against the job posting", "job_matching"),
    ("Rank suitable job opportunities for my profile", "job_matching"),
    ("Check resume vs job description similarity", "job_matching"),
    ("Find top matching jobs from my uploaded resume", "job_matching"),
    # task_scheduling
    ("Create a weekly learning schedule", "task_scheduling"),
    ("Which task should I complete first?", "task_scheduling"),
    ("Prioritize my pending tasks and deadlines", "task_scheduling"),
    ("Generate my daily and weekly study plan", "task_scheduling"),
    ("Do I have any overdue tasks?", "task_scheduling"),
    ("Suggest schedule adjustments for my tasks", "task_scheduling"),
    ("Rank my academic and career tasks by urgency", "task_scheduling"),
    ("What is my next best task to work on right now?", "task_scheduling"),
    ("Organize my week based on study hours", "task_scheduling"),
    ("Autonomously schedule my learning tasks", "task_scheduling"),
    # integrated_plan
    ("How can I improve my career readiness?", "integrated_plan"),
    ("Create a complete integrated career development plan", "integrated_plan"),
    ("Run all agents to plan my Machine Learning Engineer journey", "integrated_plan"),
    ("Coordinate CareerPilot, JobMatch, LibraryBot, and TaskGenie for me", "integrated_plan"),
    ("Give me an end to end roadmap with jobs books and tasks", "integrated_plan"),
    ("Full multi-agent analysis for my career goal", "integrated_plan"),
    ("Help me prepare completely for my dream job", "integrated_plan"),
    ("Combine career guidance job matching books and schedule", "integrated_plan"),
    ("What is the overall action plan to get job ready?", "integrated_plan"),
    ("Optimize my entire career strategy across all agents", "integrated_plan"),
    # progress_summary
    ("Show my overall progress and readiness", "progress_summary"),
    ("How am I progressing toward my career goal?", "progress_summary"),
    ("Summarize my skills tasks and job readiness metrics", "progress_summary"),
    ("Give me a status report on my learning progress", "progress_summary"),
    ("How many tasks have I completed and what is my readiness score?", "progress_summary"),
]


class IntentClassifier:
    """TF-IDF + LogisticRegression local intent classifier with entity extraction."""

    def __init__(self, career_titles: Optional[List[str]] = None):
        self.career_titles = career_titles or [
            "Machine Learning Engineer",
            "Data Scientist",
            "NLP Engineer",
            "Full Stack Software Engineer",
            "Data Engineer",
            "Cloud & DevOps Engineer",
            "Cybersecurity Analyst",
            "AI Product & Data Analyst",
        ]
        self.skill_extractor = SkillExtractor()
        self.pipeline: Pipeline = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        preprocessor=preprocess_for_tfidf,
                        ngram_range=(1, 2),
                        sublinear_tf=True,
                    ),
                ),
                ("clf", LogisticRegression(C=4.0, max_iter=500, random_state=42)),
            ]
        )
        texts = [text for text, _ in INTENT_TRAINING_SAMPLES]
        labels = [label for _, label in INTENT_TRAINING_SAMPLES]
        self.pipeline.fit(texts, labels)
        self.classes_ = list(self.pipeline.classes_)

    def classify(self, query: str) -> Dict:
        """Predict intent, confidence, secondary intents, and extracted entities."""
        cleaned = (query or "").strip()
        if not cleaned:
            return {
                "intent": "integrated_plan",
                "confidence": 0.0,
                "scores": {},
                "entities": {"career": None, "skills": []},
            }

        probs = self.pipeline.predict_proba([cleaned])[0]
        score_map = {
            cls: round(float(prob), 4) for cls, prob in zip(self.classes_, probs)
        }
        best_idx = int(np.argmax(probs))
        best_intent = self.classes_[best_idx]
        best_conf = float(probs[best_idx])

        # Rule-boosted disambiguation when explicit domain cues are strong (word-boundary safe)
        lower = cleaned.lower()
        has_word = lambda pat: bool(re.search(pat, lower))
        if has_word(r"\b(resume|cv)\b") and has_word(r"\b(job|jobs|description|match|matching|jd)\b"):
            best_intent = "job_matching"
            best_conf = max(best_conf, 0.85)
        elif has_word(r"\bmissing\b") and has_word(r"\b(skill|skills|role)\b"):
            best_intent = "skill_gap"
            best_conf = max(best_conf, 0.85)
        elif has_word(r"\b(book|books|read|reading|library|textbook|textbooks)\b"):
            best_intent = "book_recommendation"
            best_conf = max(best_conf, 0.85)
        elif has_word(r"\b(schedule|overdue)\b") or (has_word(r"\b(which|first)\b") and has_word(r"\btask\b")):
            best_intent = "task_scheduling"
            best_conf = max(best_conf, 0.85)
        elif has_word(r"\b(readiness|complete plan|all agents|improve my career)\b"):
            best_intent = "integrated_plan"
            best_conf = max(best_conf, 0.82)

        entities = self.extract_entities(cleaned)
        return {
            "intent": best_intent,
            "confidence": round(best_conf, 3),
            "scores": dict(sorted(score_map.items(), key=lambda x: -x[1])),
            "entities": entities,
        }

    def extract_entities(self, query: str) -> Dict:
        """Extract mentioned target career role and technical/soft skills."""
        lower = query.lower()
        matched_career = None
        for title in self.career_titles:
            if title.lower() in lower:
                matched_career = title
                break
        if matched_career is None:
            alias_map = {
                "ml engineer": "Machine Learning Engineer",
                "machine learning": "Machine Learning Engineer",
                "data science": "Data Scientist",
                "nlp": "NLP Engineer",
                "full stack": "Full Stack Software Engineer",
                "software engineer": "Full Stack Software Engineer",
                "data engineer": "Data Engineer",
                "devops": "Cloud & DevOps Engineer",
                "cloud": "Cloud & DevOps Engineer",
                "cybersecurity": "Cybersecurity Analyst",
                "security": "Cybersecurity Analyst",
                "data analyst": "AI Product & Data Analyst",
                "product analyst": "AI Product & Data Analyst",
            }
            for alias, canonical_title in alias_map.items():
                if alias in lower and canonical_title in self.career_titles:
                    matched_career = canonical_title
                    break

        skills = self.skill_extractor.extract_skill_names(query)
        return {"career": matched_career, "skills": skills}
