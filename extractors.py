import re

from bs4 import BeautifulSoup


SKILL_PATTERNS = [
    "python", "sql", "java", "javascript", "typescript", "aws", "azure", "gcp",
    "docker", "kubernetes", "spark", "airflow", "pandas", "machine learning",
    "llm", "nlp", "react", "node", "django", "flask", "fastapi",
]


def extract_email(text: str) -> str:
    match = re.search(r"[\w.\-+]+@[\w.\-]+\.\w+", text or "")
    return match.group(0) if match else ""


def extract_skills(text: str) -> list[str]:
    lower = (text or "").lower()
    return sorted({skill for skill in SKILL_PATTERNS if skill in lower})


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return " ".join(soup.get_text(" ").split())
