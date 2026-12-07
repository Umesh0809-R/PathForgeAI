"""NLP-based skill extraction and structured resume entity parsing."""

import re
from typing import Dict, List, Tuple

# Canonical skill taxonomy: canonical_name -> (category, [aliases/keywords])
SKILL_TAXONOMY: Dict[str, Tuple[str, List[str]]] = {
    "Python": ("Technical", ["python", "py", "python3"]),
    "Machine Learning": ("Technical", ["machine learning", "ml", "supervised learning", "unsupervised learning"]),
    "Deep Learning": ("Technical", ["deep learning", "dl", "neural networks", "neural network", "cnn", "rnn", "lstm"]),
    "Scikit-Learn": ("Technical", ["scikit-learn", "scikitlearn", "sklearn"]),
    "PyTorch": ("Technical", ["pytorch", "torch"]),
    "TensorFlow": ("Technical", ["tensorflow", "keras", "tf"]),
    "NLP": ("Technical", ["nlp", "natural language processing", "text mining", "spacy", "nltk", "text classification"]),
    "Transformers": ("Technical", ["transformers", "hugging face", "huggingface", "bert", "gpt", "llm", "attention"]),
    "Information Retrieval": ("Technical", ["information retrieval", "tf-idf", "tfidf", "semantic search", "bm25"]),
    "SQL": ("Technical", ["sql", "mysql", "postgresql", "postgres", "sqlite", "tsql", "plsql"]),
    "Pandas": ("Technical", ["pandas", "dataframe"]),
    "NumPy": ("Technical", ["numpy", "numerical python"]),
    "Data Visualization": ("Technical", ["data visualization", "visualization", "plotly", "matplotlib", "seaborn", "tableau", "power bi", "powerbi"]),
    "Statistics": ("Domain", ["statistics", "statistical", "hypothesis testing", "probability", "bayesian", "regression", "a/b testing"]),
    "Linear Algebra": ("Domain", ["linear algebra", "matrix", "eigenvalues", "svd", "vectors"]),
    "MLOps": ("Technical", ["mlops", "model deployment", "model monitoring", "mlflow", "kubeflow"]),
    "Docker": ("Tool", ["docker", "containerization", "containers", "dockerfile"]),
    "Kubernetes": ("Tool", ["kubernetes", "k8s", "helm"]),
    "AWS": ("Tool", ["aws", "amazon web services", "s3", "ec2", "sagemaker", "lambda"]),
    "Linux": ("Tool", ["linux", "ubuntu", "bash", "shell scripting"]),
    "CI/CD": ("Tool", ["ci/cd", "cicd", "github actions", "jenkins", "gitlab ci"]),
    "Git": ("Tool", ["git", "github", "gitlab", "version control"]),
    "JavaScript": ("Technical", ["javascript", "js", "es6", "typescript", "node.js", "nodejs"]),
    "React": ("Technical", ["react", "reactjs", "react.js", "next.js"]),
    "REST APIs": ("Technical", ["rest api", "rest apis", "restful", "fastapi", "flask", "django", "api design"]),
    "System Design": ("Domain", ["system design", "distributed systems", "microservices", "architecture", "scalability"]),
    "Apache Spark": ("Technical", ["apache spark", "spark", "pyspark"]),
    "ETL Pipelines": ("Technical", ["etl", "etl pipelines", "data pipelines", "airflow", "ingestion"]),
    "Data Modeling": ("Domain", ["data modeling", "schema design", "data warehouse", "normalization"]),
    "Network Security": ("Domain", ["network security", "firewall", "ids", "ips", "wireshark", "tcp/ip"]),
    "Cryptography": ("Domain", ["cryptography", "encryption", "tls", "ssl", "hashing", "aes", "rsa"]),
    "Penetration Testing": ("Technical", ["penetration testing", "pentesting", "ethical hacking", "metasploit", "burp suite"]),
    "SIEM": ("Tool", ["siem", "splunk", "qradar", "log analysis"]),
    "Risk Assessment": ("Domain", ["risk assessment", "vulnerability assessment", "compliance", "threat modeling"]),
    "Communication": ("Soft", ["communication", "presentation", "storytelling", "stakeholder"]),
    "Problem Solving": ("Soft", ["problem solving", "analytical thinking", "critical thinking", "algorithms", "data structures"]),
}


class SkillExtractor:
    """Extracts canonical skills and structured sections from free text or resumes."""

    def __init__(self, taxonomy: Dict[str, Tuple[str, List[str]]] | None = None):
        self.taxonomy = taxonomy or SKILL_TAXONOMY
        self._compiled_patterns: Dict[str, List[re.Pattern]] = {}
        for canonical, (_, aliases) in self.taxonomy.items():
            patterns = []
            for alias in aliases + [canonical.lower()]:
                escaped = re.escape(alias.lower())
                # Word-boundary aware match allowing symbols like c++, ci/cd, scikit-learn
                patterns.append(re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", re.IGNORECASE))
            self._compiled_patterns[canonical] = patterns

    def get_skill_category(self, skill_name: str) -> str:
        """Return taxonomy category for a canonical skill name."""
        for canonical, (category, aliases) in self.taxonomy.items():
            if canonical.lower() == skill_name.lower() or skill_name.lower() in aliases:
                return category
        return "Technical"

    def canonicalize(self, skill_text: str) -> str:
        """Map a raw skill string to its canonical taxonomy name if recognized."""
        cleaned = skill_text.strip()
        if not cleaned:
            return ""
        for canonical, (_, aliases) in self.taxonomy.items():
            if cleaned.lower() == canonical.lower() or cleaned.lower() in aliases:
                return canonical
        return cleaned

    def extract_skills(self, text: str) -> List[Dict[str, str]]:
        """Identify canonical skills present in the given text."""
        if not text:
            return []
        found = []
        for canonical, patterns in self._compiled_patterns.items():
            hits = 0
            for pat in patterns:
                hits += len(pat.findall(text))
            if hits > 0:
                category = self.taxonomy[canonical][0]
                confidence = min(1.0, 0.70 + 0.10 * hits)
                found.append(
                    {
                        "skill_name": canonical,
                        "category": category,
                        "mentions": hits,
                        "confidence": round(confidence, 2),
                    }
                )
        found.sort(key=lambda item: (-item["mentions"], item["skill_name"]))
        return found

    def extract_skill_names(self, text: str) -> List[str]:
        """Return just the list of canonical skill names extracted from text."""
        return [item["skill_name"] for item in self.extract_skills(text)]

    def extract_resume_entities(self, resume_text: str) -> Dict[str, List[str]]:
        """Extract skills, education, experience, and projects from resume text."""
        skills = self.extract_skill_names(resume_text)
        lines = [line.strip() for line in resume_text.splitlines() if line.strip()]

        education = self._extract_section_or_matches(
            lines,
            section_headers=("education", "academic", "qualification"),
            keyword_regex=r"(b\.?tech|b\.?e\.?|b\.?sc|m\.?tech|m\.?sc|bachelor|master|ph\.?d|university|college|gpa|cgpa)",
        )
        experience = self._extract_section_or_matches(
            lines,
            section_headers=("experience", "employment", "internship", "work history"),
            keyword_regex=r"(intern|engineer|developer|analyst|scientist|researcher|worked|built|designed|deployed|20\d{2})",
        )
        projects = self._extract_section_or_matches(
            lines,
            section_headers=("project", "projects", "publications"),
            keyword_regex=r"(project|built|developed|implemented|classifier|system|application|dashboard|pipeline)",
        )

        return {
            "skills": skills,
            "education": education[:6],
            "experience": experience[:6],
            "projects": projects[:6],
        }

    def _extract_section_or_matches(
        self,
        lines: List[str],
        section_headers: Tuple[str, ...],
        keyword_regex: str,
    ) -> List[str]:
        stop_headers = (
            "education",
            "academic",
            "experience",
            "employment",
            "internship",
            "project",
            "projects",
            "skill",
            "skills",
            "certification",
            "summary",
            "objective",
        )
        captured: List[str] = []
        in_section = False
        for line in lines:
            lower = line.lower().strip(": ")
            if any(lower == h or lower.startswith(h + " ") for h in section_headers) and len(line) < 45:
                in_section = True
                continue
            if in_section and any(lower == h or lower.startswith(h + ":") for h in stop_headers) and len(line) < 45:
                in_section = False
                continue
            if in_section and len(line) > 8:
                captured.append(line)

        if not captured:
            pattern = re.compile(keyword_regex, re.IGNORECASE)
            for line in lines:
                if pattern.search(line) and len(line) > 12:
                    captured.append(line)

        # Deduplicate preserving order
        seen = set()
        unique = []
        for item in captured:
            if item not in seen:
                seen.add(item)
                unique.append(item)
        return unique
