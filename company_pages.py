import requests

from jobs.extractors import extract_email, extract_skills, html_to_text


def scrape_company_career_page(url: str, title_hint: str = "Open Role") -> dict:
    response = requests.get(url, timeout=20, headers={"User-Agent": "AIJobAgent/1.0"})
    response.raise_for_status()
    text = html_to_text(response.text)
    return {
        "source": "company",
        "title": title_hint,
        "company": "",
        "location": "",
        "description": text[:10000],
        "recruiter_email": extract_email(text),
        "skills_required": ", ".join(extract_skills(text)),
        "url": url,
    }
