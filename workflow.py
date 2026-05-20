from datetime import date
from pathlib import Path

from agents.ats_engine import ATSMatchEngine, ATSResult
from agents.email_generator import RecruiterEmailGenerator
from agents.resume_tailor import ResumeTailor
from database.db import Database
from memory.vector_store import VectorMemory


class ApplicationWorkflow:
    def __init__(self):
        self.db = Database()
        self.ats = ATSMatchEngine()
        self.tailor = ResumeTailor()
        self.emailer = RecruiterEmailGenerator()
        self.memory = VectorMemory()

    def analyze(self, resume_id: int, resume_text: str, job: dict) -> ATSResult:
        result = self.ats.score(resume_text, job.get("description", ""))
        self.memory.add("analysis", f"Resume {resume_id} scored {result.match_percentage}% for {job.get('company')} {job.get('title')}")
        return result

    def tailor_resume(self, resume_text: str, job: dict, file_stem: str) -> tuple[str, Path, Path]:
        content = self.tailor.tailor(resume_text, job.get("description", ""))
        docx = self.tailor.save_docx(content, file_stem)
        pdf = self.tailor.save_pdf(content, file_stem)
        self.memory.add("tailored_resume", content, {"docx": str(docx), "pdf": str(pdf)})
        return content, docx, pdf

    def email(self, resume_summary: str, job: dict, recipient: str, file_stem: str) -> tuple[str, Path]:
        content = self.emailer.generate(resume_summary, job.get("description", ""), recipient)
        path = self.emailer.save(content, file_stem)
        self.memory.add("recruiter_email", content, {"path": str(path), "recipient": recipient})
        return content, path

    def save_application(self, job_id: int | None, resume_id: int | None, job: dict, status: str, notes: str, resume_path: str = "", email_path: str = "") -> int:
        payload = {
            "job_id": job_id,
            "resume_id": resume_id,
            "company": job.get("company"),
            "role": job.get("title"),
            "date_applied": date.today().isoformat(),
            "status": status,
            "follow_up_date": "",
            "recruiter_contact": job.get("recruiter_email"),
            "notes": notes,
            "tailored_resume_path": resume_path,
            "email_path": email_path,
        }
        app_id = self.db.insert_application(payload)
        self.memory.add("application", f"Saved application {app_id}: {payload}")
        return app_id
