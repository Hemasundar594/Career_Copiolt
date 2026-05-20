import re
from pathlib import Path
from typing import Any

from docx import Document
from PyPDF2 import PdfReader

from agents.openai_service import OpenAIService
from agents.prompts import RESUME_PARSE_PROMPT


COMMON_SKILLS = {
    "python", "sql", "aws", "azure", "gcp", "docker", "kubernetes", "streamlit",
    "pandas", "numpy", "spark", "airflow", "machine learning", "deep learning",
    "nlp", "llm", "openai", "tensorflow", "pytorch", "fastapi", "django",
    "flask", "react", "javascript", "typescript", "excel", "tableau", "power bi",
}


class ResumeParser:
    def __init__(self, ai: OpenAIService | None = None):
        self.ai = ai or OpenAIService()

    def extract_text(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if suffix == ".docx":
            doc = Document(str(path))
            return "\n".join(p.text for p in doc.paragraphs)
        if suffix == ".txt":
            return path.read_text(encoding="utf-8")
        raise ValueError("Only PDF, DOCX, and TXT resumes are supported.")

    def parse(self, resume_text: str) -> dict[str, Any]:
        if self.ai.enabled:
            parsed = self.ai.generate_json(RESUME_PARSE_PROMPT.format(resume_text=resume_text[:12000]))
            if "raw" not in parsed:
                return parsed
        return self._heuristic_parse(resume_text)

    def _heuristic_parse(self, text: str) -> dict[str, Any]:
        lower = text.lower()
        skills = sorted(skill for skill in COMMON_SKILLS if skill in lower)
        keywords = sorted(set(re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-]{2,}\b", text)))[:80]
        return {
            "skills": skills,
            "experience": self._section(text, "experience"),
            "education": self._section(text, "education"),
            "certifications": self._section(text, "certifications"),
            "keywords": keywords,
            "summary": text[:800],
        }

    @staticmethod
    def _section(text: str, heading: str) -> str:
        pattern = rf"(?is){heading}\s*(.*?)(?:\n[A-Z][A-Z ]{{3,}}\n|$)"
        match = re.search(pattern, text)
        return match.group(1).strip()[:1500] if match else ""
