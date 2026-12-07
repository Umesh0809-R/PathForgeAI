"""Local NLP text preprocessing with NLTK support and offline fallbacks."""

import re
from typing import List

try:
    from nltk.corpus import stopwords as nltk_stopwords
    from nltk.stem import PorterStemmer

    _STEMMER = PorterStemmer()
    try:
        _STOPWORDS = set(nltk_stopwords.words("english"))
    except LookupError:
        _STOPWORDS = None
except Exception:
    _STEMMER = None
    _STOPWORDS = None

FALLBACK_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "he", "in", "is", "it", "its", "of", "on", "or", "that", "the", "this", "to",
    "was", "were", "will", "with", "you", "your", "we", "our", "they", "their",
    "can", "could", "should", "would", "about", "into", "over", "under", "using",
    "use", "used", "such", "also", "more", "most", "very", "all", "any", "both",
    "each", "few", "other", "some", "no", "nor", "not", "only", "own", "same",
    "so", "than", "too", "what", "which", "who", "whom", "how", "when", "where",
    "why", "i", "me", "my", "myself", "am", "been", "being", "do", "does", "did",
    "doing", "but", "if", "while", "during", "before", "after", "above", "below",
}

ACTIVE_STOPWORDS = _STOPWORDS if _STOPWORDS else FALLBACK_STOPWORDS


def clean_text(text: str) -> str:
    """Normalize text while preserving technical symbols like c++, c#, .net, ci/cd."""
    if not text:
        return ""
    lowered = text.lower()
    lowered = lowered.replace("c++", "cplusplus").replace("c#", "csharp")
    lowered = lowered.replace("ci/cd", "cicd").replace("scikit-learn", "scikitlearn")
    cleaned = re.sub(r"[^a-z0-9\s\-\.]", " ", lowered)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def tokenize(text: str, remove_stopwords: bool = True, stem: bool = False) -> List[str]:
    """Tokenize and optionally remove stopwords and stem tokens."""
    cleaned = clean_text(text)
    if not cleaned:
        return []
    tokens = re.findall(r"[a-z0-9][a-z0-9\-\.]*", cleaned)
    if remove_stopwords:
        tokens = [t for t in tokens if t not in ACTIVE_STOPWORDS and len(t) > 1]
    if stem and _STEMMER is not None:
        tokens = [_STEMMER.stem(t) for t in tokens]
    return tokens


def preprocess_for_tfidf(text: str) -> str:
    """Return normalized space-joined tokens ready for TF-IDF vectorization."""
    return " ".join(tokenize(text, remove_stopwords=True, stem=False))
