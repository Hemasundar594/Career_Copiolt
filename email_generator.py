from pathlib import Path

from agents.openai_service import OpenAIService
from agents.prompts import EMAIL_PROMPT
from config import EMAIL_DIR


class RecruiterEmailGenerator:
    def __init__(self, ai: OpenAIService | None = None):
        self.ai = ai or OpenAIService()

    def generate(self, resume_summary: str, job_description: str, recipient: str) -> str:
        prompt = EMAIL_PROMPT.format(
            resume_summary=resume_summary,
            job_description=job_description,
            recipient=recipient or "Hiring team",
        )
        return self.ai.generate_text(prompt)

    def save(self, content: str, file_stem: str) -> Path:
        path = EMAIL_DIR / f"{file_stem}.txt"
        path.write_text(content, encoding="utf-8")
        return path
