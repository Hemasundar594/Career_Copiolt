from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

from agents.ats_engine import ATSMatchEngine
from agents.email_generator import RecruiterEmailGenerator
from agents.openai_service import OpenAIService
from agents.resume_tailor import ResumeTailor
from config import UPLOAD_DIR
from database.db import Database
from jobs.auto_apply import AutoApplyAssistant
from jobs.company_pages import scrape_company_career_page
from jobs.search import JobSearchService, demo_jobs
from memory.vector_store import VectorMemory
from resumes.parser import ResumeParser


st.set_page_config(page_title="AI Job Application Agent", page_icon="briefcase", layout="wide")


@st.cache_resource
def services():
    return {
        "db": Database(),
        "ai": OpenAIService(),
        "parser": ResumeParser(),
        "ats": ATSMatchEngine(),
        "tailor": ResumeTailor(),
        "emailer": RecruiterEmailGenerator(),
        "memory": VectorMemory(),
        "search": JobSearchService(),
    }


svc = services()
db: Database = svc["db"]

st.sidebar.title("AI Job Agent")
page = st.sidebar.radio(
    "Navigation",
    ["Workflow", "Job Search", "Resume Parser", "ATS Match", "Tailor Resume", "Recruiter Email", "Tracker", "Auto Apply", "Memory"],
)


def save_upload(uploaded) -> Path:
    path = UPLOAD_DIR / uploaded.name
    path.write_bytes(uploaded.getbuffer())
    return path


def job_input() -> dict:
    st.subheader("Target Job")
    title = st.text_input("Role title", value=st.session_state.get("job_title", ""))
    company = st.text_input("Company", value=st.session_state.get("job_company", ""))
    location = st.text_input("Location", value=st.session_state.get("job_location", ""))
    recruiter = st.text_input("Recruiter email", value=st.session_state.get("job_recruiter", ""))
    description = st.text_area("Job description", value=st.session_state.get("job_description", ""), height=260)
    return {"title": title, "company": company, "location": location, "recruiter_email": recruiter, "description": description}


def resume_upload() -> tuple[int | None, str, dict]:
    uploaded = st.file_uploader("Upload resume", type=["pdf", "docx", "txt"])
    if not uploaded:
        return st.session_state.get("resume_id"), st.session_state.get("resume_text", ""), st.session_state.get("resume_parsed", {})
    path = save_upload(uploaded)
    text = svc["parser"].extract_text(path)
    parsed = svc["parser"].parse(text)
    resume_id = db.insert_resume(uploaded.name, text, parsed)
    svc["memory"].add("resume", text, {"resume_id": resume_id, "file_name": uploaded.name})
    st.session_state["resume_id"] = resume_id
    st.session_state["resume_text"] = text
    st.session_state["resume_parsed"] = parsed
    st.success(f"Resume parsed and saved as record {resume_id}.")
    return resume_id, text, parsed


if page == "Workflow":
    st.title("AI-Powered Job Application Workflow")
    left, right = st.columns([1, 1])
    with left:
        resume_id, resume_text, parsed = resume_upload()
    with right:
        job = job_input()

    if st.button("Run Full Agent Workflow", type="primary", use_container_width=True):
        if not resume_text or not job["description"]:
            st.error("Upload a resume and add a job description first.")
        else:
            job_id = db.insert_job({**job, "source": "manual", "skills_required": "", "url": ""})
            ats = svc["ats"].score(resume_text, job["description"], parsed.get("skills", []))
            tailored = svc["tailor"].tailor(resume_text, job["description"])
            docx = svc["tailor"].save_docx(tailored, f"resume_{resume_id}_job_{job_id}")
            pdf = svc["tailor"].save_pdf(tailored, f"resume_{resume_id}_job_{job_id}")
            email = svc["emailer"].generate(parsed.get("summary", resume_text[:800]), job["description"], job.get("recruiter_email") or job.get("company"))
            email_path = svc["emailer"].save(email, f"email_{resume_id}_job_{job_id}")
            app_id = db.insert_application({
                "job_id": job_id,
                "resume_id": resume_id,
                "company": job["company"],
                "role": job["title"],
                "date_applied": date.today().isoformat(),
                "status": "Ready to apply",
                "follow_up_date": "",
                "recruiter_contact": job.get("recruiter_email"),
                "notes": f"ATS score: {ats.match_percentage}%",
                "tailored_resume_path": str(docx),
                "email_path": str(email_path),
            })
            svc["memory"].add("workflow", f"Application {app_id} for {job['company']} {job['title']} scored {ats.match_percentage}%")
            st.metric("ATS Match", f"{ats.match_percentage}%")
            st.progress(min(int(ats.match_percentage), 100))
            st.write("Missing keywords:", ", ".join(ats.missing_keywords[:20]) or "None")
            st.download_button("Download tailored DOCX", docx.read_bytes(), file_name=docx.name)
            st.download_button("Download tailored PDF", pdf.read_bytes(), file_name=pdf.name)
            st.text_area("Recruiter email", email, height=220)
            st.success(f"Application saved as record {app_id}.")

elif page == "Job Search":
    st.title("Job Search")
    query = st.text_input("Search query", "AI Engineer")
    location = st.text_input("Location", "Remote")
    sources = st.multiselect("Sources", ["linkedin", "indeed", "dice"], default=["linkedin", "indeed", "dice"])
    company_url = st.text_input("Optional company career page URL")
    use_demo = st.checkbox("Use demo result instead of live browser search", value=True)
    if st.button("Find Jobs", type="primary"):
        jobs = demo_jobs(query, location) if use_demo else svc["search"].search(query, location, sources)
        if company_url:
            jobs.append(scrape_company_career_page(company_url, query))
        for job in jobs:
            job_id = db.insert_job(job)
            svc["memory"].add("job", job.get("description", ""), {"job_id": job_id, "company": job.get("company")})
        st.dataframe(pd.DataFrame(jobs), use_container_width=True)
        st.success(f"Saved {len(jobs)} job listing(s).")

elif page == "Resume Parser":
    st.title("Resume Upload & Parsing")
    _, resume_text, parsed = resume_upload()
    if resume_text:
        st.json(parsed)
        st.text_area("Extracted text", resume_text, height=300)

elif page == "ATS Match":
    st.title("ATS Match Engine")
    _, resume_text, parsed = resume_upload()
    job = job_input()
    if st.button("Analyze Match", type="primary"):
        result = svc["ats"].score(resume_text, job["description"], parsed.get("skills", []))
        st.metric("ATS match", f"{result.match_percentage}%")
        st.progress(min(int(result.match_percentage), 100))
        st.write("Semantic similarity:", f"{result.semantic_similarity}%")
        st.write("Keyword score:", f"{result.keyword_score}%")
        st.write("Missing keywords:", ", ".join(result.missing_keywords))
        st.write("Skill gaps:", ", ".join(result.skill_gaps))
        st.write("Suggestions")
        for suggestion in result.suggestions:
            st.write("-", suggestion)

elif page == "Tailor Resume":
    st.title("Resume Tailoring Agent")
    resume_id, resume_text, _ = resume_upload()
    job = job_input()
    if st.button("Generate Tailored Resume", type="primary"):
        content = svc["tailor"].tailor(resume_text, job["description"])
        stem = f"tailored_resume_{resume_id or 'manual'}"
        docx = svc["tailor"].save_docx(content, stem)
        pdf = svc["tailor"].save_pdf(content, stem)
        st.markdown(content)
        st.download_button("Download DOCX", docx.read_bytes(), file_name=docx.name)
        st.download_button("Download PDF", pdf.read_bytes(), file_name=pdf.name)

elif page == "Recruiter Email":
    st.title("Recruiter Email Generator")
    _, resume_text, parsed = resume_upload()
    job = job_input()
    recipient = st.text_input("Recipient", job.get("recruiter_email") or job.get("company") or "Hiring team")
    if st.button("Generate Email", type="primary"):
        summary = parsed.get("summary", resume_text[:800])
        email = svc["emailer"].generate(summary, job["description"], recipient)
        path = svc["emailer"].save(email, f"recruiter_email_{date.today().isoformat()}")
        st.text_area("Generated email", email, height=260)
        st.download_button("Download email", path.read_bytes(), file_name=path.name)

elif page == "Tracker":
    st.title("Application Tracker")
    with st.form("manual_application"):
        company = st.text_input("Company")
        role = st.text_input("Role")
        status = st.selectbox("Status", ["Saved", "Ready to apply", "Applied", "Interviewing", "Offer", "Rejected", "Withdrawn"])
        follow_up = st.date_input("Follow-up date", value=date.today())
        recruiter = st.text_input("Recruiter contact")
        notes = st.text_area("Notes")
        if st.form_submit_button("Save Application"):
            db.insert_application({
                "company": company,
                "role": role,
                "date_applied": date.today().isoformat(),
                "status": status,
                "follow_up_date": follow_up.isoformat(),
                "recruiter_contact": recruiter,
                "notes": notes,
            })
            st.success("Application saved.")
    st.dataframe(db.table("applications"), use_container_width=True)

elif page == "Auto Apply":
    st.title("Approval-First Auto Apply")
    st.caption("This opens a browser, pre-fills common fields when selectors are available, uploads the selected resume, and pauses before final submission.")
    application_url = st.text_input("Application URL")
    resume_file = st.file_uploader("Resume to upload", type=["pdf", "docx"])
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Full name")
        email = st.text_input("Email")
    with col2:
        phone = st.text_input("Phone")
        location = st.text_input("Location")
    approved = st.checkbox("I reviewed the target site rules and want to open the application browser.")
    if st.button("Open Auto Apply Assistant", type="primary"):
        if not approved or not application_url or not resume_file:
            st.error("Add the URL, upload a resume, and confirm manual review before continuing.")
        else:
            path = save_upload(resume_file)
            message = AutoApplyAssistant().run(
                application_url,
                path,
                {"name": name, "email": email, "phone": phone, "location": location},
            )
            st.success(message)

elif page == "Memory":
    st.title("Memory & Context")
    query = st.text_input("Search memory", "Python AI engineer")
    if st.button("Search Memory"):
        st.json(svc["memory"].search(query))
    st.subheader("Database")
    tab_jobs, tab_apps, tab_resumes, tab_recruiters = st.tabs(["Jobs", "Applications", "Resumes", "Recruiters"])
    with tab_jobs:
        st.dataframe(db.table("jobs"), use_container_width=True)
    with tab_apps:
        st.dataframe(db.table("applications"), use_container_width=True)
    with tab_resumes:
        st.dataframe(db.table("resumes"), use_container_width=True)
    with tab_recruiters:
        st.dataframe(db.table("recruiters"), use_container_width=True)
