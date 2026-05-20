from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from agents.openai_service import OpenAIService
from agents.prompts import RESUME_TAILOR_PROMPT
from config import TAILORED_DIR


class ResumeTailor:
    def __init__(self, ai: OpenAIService | None = None):
        self.ai = ai or OpenAIService()

    def tailor(self, resume_text: str, job_description: str) -> str:
        prompt = RESUME_TAILOR_PROMPT.format(resume_text=resume_text, job_description=job_description)
        return self.ai.generate_text(prompt)

    def save_docx(self, content: str, file_stem: str) -> Path:
        path = TAILORED_DIR / f"{file_stem}.docx"
        doc = Document()
        doc.add_heading("Tailored Resume", level=1)
        for block in content.splitlines():
            if block.strip().startswith("#"):
                doc.add_heading(block.replace("#", "").strip(), level=2)
            elif block.strip():
                doc.add_paragraph(block.strip())
        doc.save(path)
        return path

    def save_pdf(self, content: str, file_stem: str) -> Path:
        path = TAILORED_DIR / f"{file_stem}.pdf"
        pdf = canvas.Canvas(str(path), pagesize=LETTER)
        width, height = LETTER
        y = height - 72
        pdf.setFont("Helvetica", 10)
        for line in content.splitlines():
            if y < 72:
                pdf.showPage()
                pdf.setFont("Helvetica", 10)
                y = height - 72
            pdf.drawString(72, y, line[:110])
            y -= 14
        pdf.save()
        return path
