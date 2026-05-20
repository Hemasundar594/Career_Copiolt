import re
from dataclasses import dataclass

import numpy as np
from sentence_transformers import SentenceTransformer

from config import EMBEDDING_MODEL


@dataclass
class ATSResult:
    match_percentage: float
    semantic_similarity: float
    keyword_score: float
    missing_keywords: list[str]
    skill_gaps: list[str]
    suggestions: list[str]


class ATSMatchEngine:
    def __init__(self, model_name: str = EMBEDDING_MODEL):
        self.model = SentenceTransformer(model_name)

    def score(self, resume_text: str, job_description: str, resume_skills: list[str] | None = None) -> ATSResult:
        resume_keywords = self._keywords(resume_text)
        job_keywords = self._keywords(job_description)
        missing = sorted(job_keywords - resume_keywords)
        overlap = job_keywords & resume_keywords
        keyword_score = len(overlap) / max(len(job_keywords), 1)
        semantic = self._semantic_similarity(resume_text, job_description)
        final = (semantic * 0.65 + keyword_score * 0.35) * 100
        gaps = [kw for kw in missing if self._looks_like_skill(kw)][:20]
        suggestions = self._suggestions(final, missing, gaps)
        return ATSResult(
            match_percentage=round(final, 1),
            semantic_similarity=round(semantic * 100, 1),
            keyword_score=round(keyword_score * 100, 1),
            missing_keywords=missing[:35],
            skill_gaps=gaps,
            suggestions=suggestions,
        )

    def _semantic_similarity(self, resume_text: str, job_description: str) -> float:
        embeddings = self.model.encode([resume_text[:6000], job_description[:6000]], normalize_embeddings=True)
        return float(np.dot(embeddings[0], embeddings[1]))

    @staticmethod
    def _keywords(text: str) -> set[str]:
        stop = {
            "and", "the", "with", "for", "you", "our", "are", "will", "from", "that",
            "this", "your", "have", "has", "job", "role", "work", "team", "years",
        }
        words = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.\-]{2,}\b", text.lower())
        return {word for word in words if word not in stop and len(word) > 2}

    @staticmethod
    def _looks_like_skill(keyword: str) -> bool:
        skill_hints = ["python", "sql", "aws", "api", "ml", "ai", "data", "cloud", "react", "java", "spark"]
        return any(hint in keyword for hint in skill_hints)

    @staticmethod
    def _suggestions(score: float, missing: list[str], gaps: list[str]) -> list[str]:
        suggestions = []
        if score < 70:
            suggestions.append("Add a targeted summary that mirrors the role's primary responsibilities.")
        if missing:
            suggestions.append("Naturally include missing job keywords where your experience supports them.")
        if gaps:
            suggestions.append("Address skill gaps with projects, coursework, certifications, or adjacent experience.")
        suggestions.append("Quantify impact in experience bullets using metrics, scope, and business outcomes.")
        return suggestions
