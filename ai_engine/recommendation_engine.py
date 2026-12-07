"""AI Recommendation Engines: Career Decision Tree + Rule Engine and Content-Based Book Recommender."""

from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.tree import DecisionTreeClassifier

from utils.helpers import safe_json_loads
from utils.text_processor import preprocess_for_tfidf


class CareerRecommendationEngine:
    """Combines Rule-Based Expert System, Decision Tree Classifier, and Skill Gap Scoring."""

    EDUCATION_RANK = {
        "high school": 1,
        "diploma": 2,
        "undergraduate": 3,
        "bachelor": 3,
        "postgraduate": 4,
        "master": 4,
        "phd": 5,
    }

    def __init__(self, career_catalog: List[Dict]):
        """Initialize with career_paths joined with career_skills rows."""
        self.career_catalog = career_catalog
        self.all_skills = sorted(
            {
                cs["skill_name"]
                for career in career_catalog
                for cs in career.get("skills", [])
            }
        )
        self.all_interests = sorted(
            {
                tag.lower()
                for career in career_catalog
                for tag in safe_json_loads(career.get("interest_tags"), [])
            }
        )
        self.decision_tree: Optional[DecisionTreeClassifier] = None
        self.feature_names: List[str] = []
        self.class_titles: List[str] = []
        self._train_decision_tree()

    def _build_feature_vector(
        self,
        student_skills: Dict[str, int],
        student_interests: List[str],
        education_level: str,
        experience_years: float,
    ) -> np.ndarray:
        skill_vec = [
            min(1.0, student_skills.get(skill, 0) / 5.0) for skill in self.all_skills
        ]
        interest_set = {i.lower().strip() for i in student_interests}
        interest_vec = [1.0 if tag in interest_set else 0.0 for tag in self.all_interests]
        edu_norm = self.EDUCATION_RANK.get(education_level.lower().strip(), 3) / 5.0
        exp_norm = min(1.0, float(experience_years or 0.0) / 5.0)
        return np.array(skill_vec + interest_vec + [edu_norm, exp_norm], dtype=float)

    def _train_decision_tree(self) -> None:
        """Train a local DecisionTreeClassifier on deterministic domain profiles."""
        if not self.career_catalog:
            return

        self.feature_names = (
            [f"skill:{s}" for s in self.all_skills]
            + [f"interest:{t}" for t in self.all_interests]
            + ["education_rank", "experience_norm"]
        )

        rng = np.random.default_rng(42)
        X_rows = []
        y_rows = []

        for career in self.career_catalog:
            title = career["title"]
            c_skills = {cs["skill_name"]: cs["required_proficiency"] for cs in career.get("skills", [])}
            c_interests = safe_json_loads(career.get("interest_tags"), [])
            min_edu = career.get("min_education", "Bachelor")

            # Generate deterministic prototypical & perturbed student profiles per career
            for variant in range(18):
                sampled_skills: Dict[str, int] = {}
                for s_name, req_prof in c_skills.items():
                    if variant == 0 or rng.random() > 0.22:
                        sampled_skills[s_name] = max(2, min(5, int(req_prof + rng.integers(-1, 2))))
                # Add a couple of cross-domain skills as realistic noise
                if self.all_skills and variant > 0:
                    noise_skill = self.all_skills[int(rng.integers(0, len(self.all_skills)))]
                    sampled_skills.setdefault(noise_skill, int(rng.integers(1, 4)))

                sampled_interests = [
                    tag for tag in c_interests if variant == 0 or rng.random() > 0.25
                ] or c_interests[:1]
                exp = 0.0 if variant % 3 == 0 else float(rng.choice([0.5, 1.0, 2.0, 3.0]))
                vec = self._build_feature_vector(sampled_skills, sampled_interests, min_edu, exp)
                X_rows.append(vec)
                y_rows.append(title)

        X = np.vstack(X_rows)
        y = np.array(y_rows)
        self.decision_tree = DecisionTreeClassifier(
            max_depth=8, min_samples_leaf=2, random_state=42
        )
        self.decision_tree.fit(X, y)
        self.class_titles = list(self.decision_tree.classes_)

    def apply_expert_rules(
        self,
        career: Dict,
        student_skills: Dict[str, int],
        student_interests: List[str],
        education_level: str,
        gpa: float,
    ) -> Tuple[float, List[str]]:
        """Evaluate forward-chaining domain expert rules with transparent reasoning."""
        rules_fired: List[str] = []
        rule_score = 0.0

        stu_edu_rank = self.EDUCATION_RANK.get(education_level.lower().strip(), 3)
        req_edu_rank = self.EDUCATION_RANK.get(career.get("min_education", "Bachelor").lower().strip(), 3)

        if stu_edu_rank >= req_edu_rank:
            rule_score += 20.0
            rules_fired.append(
                f"Rule E1 (Passed): Education '{education_level}' meets minimum '{career.get('min_education')}'."
            )
        else:
            rule_score += 8.0
            rules_fired.append(
                f"Rule E1 (Partial): Education '{education_level}' is below '{career.get('min_education')}'."
            )

        core_skills = [cs for cs in career.get("skills", []) if cs.get("is_core", 1) == 1]
        matched_core = [cs["skill_name"] for cs in core_skills if cs["skill_name"] in student_skills]
        core_ratio = len(matched_core) / max(1, len(core_skills))

        if core_ratio >= 0.6:
            rule_score += 35.0
            rules_fired.append(
                f"Rule S1 (Strong): Covers {len(matched_core)}/{len(core_skills)} core skills ({', '.join(matched_core[:4])})."
            )
        elif core_ratio >= 0.3:
            rule_score += 22.0
            rules_fired.append(
                f"Rule S2 (Developing): Covers {len(matched_core)}/{len(core_skills)} core skills."
            )
        else:
            rule_score += 8.0
            rules_fired.append(
                f"Rule S3 (Foundational Gap): Only {len(matched_core)}/{len(core_skills)} core skills present."
            )

        c_interests = {t.lower() for t in safe_json_loads(career.get("interest_tags"), [])}
        s_interests = {t.lower() for t in student_interests}
        overlap = sorted(c_interests & s_interests)
        if overlap:
            rule_score += min(25.0, 10.0 + 5.0 * len(overlap))
            rules_fired.append(
                f"Rule I1 (Aligned): Student interests match domain tags ({', '.join(overlap)})."
            )
        else:
            rules_fired.append("Rule I2 (Neutral): No direct interest tag overlap yet.")

        if career.get("difficulty_level") == "Advanced" and gpa >= 8.0:
            rule_score += 20.0
            rules_fired.append(
                f"Rule A1 (Readiness Boost): GPA {gpa:.1f} supports Advanced track rigor."
            )
        elif career.get("difficulty_level") != "Advanced":
            rule_score += 15.0
            rules_fired.append(
                f"Rule A2 (Accessible Track): Difficulty '{career.get('difficulty_level')}' fits current academic stage."
            )
        else:
            rule_score += 10.0
            rules_fired.append(
                f"Rule A3 (Stretch Goal): Advanced track requires structured prerequisite prep."
            )

        return min(100.0, round(rule_score, 2)), rules_fired

    def get_decision_path_explanation(self, feature_vec: np.ndarray) -> List[str]:
        """Extract human-readable decision tree path for explainable AI (XAI)."""
        if self.decision_tree is None:
            return []
        tree = self.decision_tree.tree_
        node_indicator = self.decision_tree.decision_path(feature_vec.reshape(1, -1))
        node_index = node_indicator.indices[
            node_indicator.indptr[0] : node_indicator.indptr[1]
        ]
        steps = []
        for node_id in node_index:
            if tree.children_left[node_id] == tree.children_right[node_id]:
                continue
            feat_idx = tree.feature[node_id]
            feat_name = self.feature_names[feat_idx]
            threshold = tree.threshold[node_id]
            val = feature_vec[feat_idx]
            direction = "<=" if val <= threshold else ">"
            steps.append(f"{feat_name} ({val:.2f} {direction} {threshold:.2f})")
        return steps[:5]

    def recommend_careers(
        self,
        student_profile: Dict,
        student_skills: Dict[str, int],
        feedback_adjustments: Optional[Dict[str, float]] = None,
    ) -> List[Dict]:
        """Rank all career paths using Skill Alignment + Decision Tree + Expert Rules + Feedback."""
        interests = safe_json_loads(student_profile.get("interests"), [])
        education_level = student_profile.get("education_level", "Undergraduate")
        experience_years = float(student_profile.get("experience_years", 0.0) or 0.0)
        gpa = float(student_profile.get("gpa", 7.5) or 7.5)
        feedback_adjustments = feedback_adjustments or {}

        feature_vec = self._build_feature_vector(
            student_skills, interests, education_level, experience_years
        )
        dt_probs: Dict[str, float] = {}
        dt_path: List[str] = []
        if self.decision_tree is not None:
            probs = self.decision_tree.predict_proba(feature_vec.reshape(1, -1))[0]
            dt_probs = {cls: float(prob) * 100.0 for cls, prob in zip(self.class_titles, probs)}
            dt_path = self.get_decision_path_explanation(feature_vec)

        results = []
        for career in self.career_catalog:
            title = career["title"]
            req_skills = career.get("skills", [])

            total_weight = sum(float(cs["importance_weight"]) for cs in req_skills) or 1.0
            earned_weight = 0.0
            matched_skills = []
            missing_skills = []

            for cs in req_skills:
                s_name = cs["skill_name"]
                w = float(cs["importance_weight"])
                req_prof = int(cs["required_proficiency"])
                stu_prof = student_skills.get(s_name, 0)
                if stu_prof > 0:
                    prof_ratio = min(1.0, stu_prof / max(1, req_prof))
                    earned_weight += w * prof_ratio
                    matched_skills.append(
                        {
                            "skill_name": s_name,
                            "current_proficiency": stu_prof,
                            "required_proficiency": req_prof,
                            "importance_weight": w,
                            "needs_level_up": stu_prof < req_prof,
                        }
                    )
                else:
                    missing_skills.append(
                        {
                            "skill_name": s_name,
                            "required_proficiency": req_prof,
                            "importance_weight": w,
                            "is_core": bool(cs.get("is_core", 1)),
                        }
                    )

            missing_skills.sort(key=lambda m: (-int(m["is_core"]), -m["importance_weight"]))
            skill_score = round((earned_weight / total_weight) * 100.0, 2)
            rule_score, rules_fired = self.apply_expert_rules(
                career, student_skills, interests, education_level, gpa
            )
            dt_score = round(dt_probs.get(title, 0.0), 2)

            fb_delta = float(feedback_adjustments.get(title, 0.0))
            composite_score = round(
                max(0.0, min(100.0, 0.50 * skill_score + 0.30 * rule_score + 0.20 * dt_score + fb_delta)),
                2,
            )

            results.append(
                {
                    "career_id": career["id"],
                    "title": title,
                    "domain": career["domain"],
                    "description": career["description"],
                    "avg_salary_range": career["avg_salary_range"],
                    "growth_outlook": career["growth_outlook"],
                    "difficulty_level": career["difficulty_level"],
                    "certifications": safe_json_loads(career.get("recommended_certifications"), []),
                    "composite_score": composite_score,
                    "skill_match_score": skill_score,
                    "expert_rule_score": rule_score,
                    "decision_tree_prob": dt_score,
                    "feedback_adjustment": round(fb_delta, 2),
                    "matched_skills": matched_skills,
                    "missing_skills": missing_skills,
                    "rules_fired": rules_fired,
                    "decision_tree_path": dt_path,
                }
            )

        results.sort(key=lambda r: -r["composite_score"])
        return results


class BookRecommendationEngine:
    """Content-based TF-IDF + Cosine Similarity + Skill-Gap Book Recommendation Engine."""

    def __init__(self, books: List[Dict]):
        self.books = books
        self.vectorizer: Optional[TfidfVectorizer] = None
        self.book_matrix = None
        self._fit_corpus()

    def _book_document(self, book: Dict) -> str:
        skills_text = " ".join(book.get("skills", []))
        return (
            f"{book.get('title', '')} {book.get('author', '')} "
            f"{book.get('category', '')} {skills_text} {skills_text} {book.get('description', '')}"
        )

    def _fit_corpus(self) -> None:
        if not self.books:
            return
        docs = [self._book_document(book) for book in self.books]
        self.vectorizer = TfidfVectorizer(
            preprocessor=preprocess_for_tfidf,
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self.book_matrix = self.vectorizer.fit_transform(docs)

    def recommend(
        self,
        target_skills: List[str],
        interests: Optional[List[str]] = None,
        query_text: str = "",
        career_goal: str = "",
        feedback_adjustments: Optional[Dict[str, float]] = None,
        top_n: int = 8,
        only_available: bool = False,
    ) -> List[Dict]:
        """Recommend books ranked by TF-IDF cosine similarity + direct skill-gap coverage."""
        if not self.books or self.vectorizer is None or self.book_matrix is None:
            return []

        interests = interests or []
        feedback_adjustments = feedback_adjustments or {}
        query_parts = [
            query_text,
            career_goal,
            " ".join(target_skills),
            " ".join(target_skills),  # emphasize missing skills
            " ".join(interests),
        ]
        combined_query = " ".join(p for p in query_parts if p).strip()
        if not combined_query:
            combined_query = "machine learning python data science software engineering"

        query_vec = self.vectorizer.transform([combined_query])
        similarities = cosine_similarity(query_vec, self.book_matrix).flatten()

        target_lower = {s.lower() for s in target_skills}
        scored_books = []

        for idx, book in enumerate(self.books):
            if only_available and int(book.get("available_copies", 0)) <= 0:
                continue

            book_skills = book.get("skills", [])
            covered_skills = [s for s in book_skills if s.lower() in target_lower]
            skill_overlap_ratio = len(covered_skills) / max(1, len(target_lower)) if target_lower else 0.0

            tfidf_sim = float(similarities[idx])
            avail_bonus = 0.08 if int(book.get("available_copies", 0)) > 0 else -0.10
            rating_norm = float(book.get("rating", 4.5)) / 5.0 * 0.10
            fb_delta = float(feedback_adjustments.get(book["title"], 0.0)) / 100.0

            raw_score = 0.50 * tfidf_sim + 0.35 * skill_overlap_ratio + avail_bonus + rating_norm + fb_delta
            match_score = round(max(0.0, min(100.0, raw_score * 100.0)), 2)

            alternatives = []
            if int(book.get("available_copies", 0)) <= 0:
                alternatives = self.find_alternatives(book["id"], top_k=2)

            scored_books.append(
                {
                    **book,
                    "match_score": match_score,
                    "tfidf_similarity": round(tfidf_sim * 100.0, 2),
                    "covered_target_skills": covered_skills,
                    "is_available": int(book.get("available_copies", 0)) > 0,
                    "alternatives": alternatives,
                    "reason": self._build_reason(covered_skills, tfidf_sim, book),
                }
            )

        scored_books.sort(key=lambda b: (-b["match_score"], -b["rating"]))
        return scored_books[:top_n]

    def find_alternatives(self, book_id: int, top_k: int = 3) -> List[Dict]:
        """Suggest available content-similar alternative books when a book is out of stock."""
        if not self.books or self.book_matrix is None:
            return []
        target_idx = next((i for i, b in enumerate(self.books) if b["id"] == book_id), None)
        if target_idx is None:
            return []

        sims = cosine_similarity(self.book_matrix[target_idx], self.book_matrix).flatten()
        candidates = []
        for idx, sim in enumerate(sims):
            if idx == target_idx:
                continue
            cand = self.books[idx]
            if int(cand.get("available_copies", 0)) > 0:
                candidates.append(
                    {
                        "id": cand["id"],
                        "title": cand["title"],
                        "author": cand["author"],
                        "available_copies": cand["available_copies"],
                        "similarity_pct": round(float(sim) * 100.0, 1),
                    }
                )
        candidates.sort(key=lambda c: -c["similarity_pct"])
        return candidates[:top_k]

    @staticmethod
    def _build_reason(covered_skills: List[str], tfidf_sim: float, book: Dict) -> str:
        if covered_skills:
            return (
                f"Covers missing skill(s): {', '.join(covered_skills)} "
                f"(Content TF-IDF similarity: {tfidf_sim * 100:.1f}%)."
            )
        return (
            f"Matches your career/topic context in {book.get('category', 'Tech')} "
            f"(TF-IDF similarity: {tfidf_sim * 100:.1f}%)."
        )
