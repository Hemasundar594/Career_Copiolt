RESUME_TAILOR_PROMPT = """
You are an expert resume strategist and ATS optimization specialist.
Tailor the resume to the target job without inventing credentials, employers, degrees, dates, or tools.

Return markdown with these sections:
1. Professional Summary
2. Core Skills
3. Tailored Experience Bullets
4. ATS Keywords Added
5. Integrity Notes

Target job:
{job_description}

Current resume:
{resume_text}
"""

EMAIL_PROMPT = """
Write a concise recruiter outreach email.
Include a subject line, short introduction, role/company reference, 3 aligned skills, availability, and a polite close.
Keep it under 180 words. Do not exaggerate experience.

Candidate resume summary:
{resume_summary}

Job description:
{job_description}

Recruiter or company:
{recipient}
"""

RESUME_PARSE_PROMPT = """
Extract structured resume facts as JSON with keys:
skills, experience, education, certifications, keywords, summary.
Do not infer facts not present in the resume.

Resume text:
{resume_text}
"""
