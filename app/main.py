import os
import html
from datetime import date

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from app.components.style import apply_style
from app.services.job_discovery import discover_public_jobs
from app.services.resume_analysis import analyse_resume
from app.services.resume_generator import build_resume, export_resume_docx
from core import db, jobs as job_import, matcher, resume_parser, tailor


load_dotenv()
DB_PATH = os.getenv("APOLLO_DB_PATH", os.path.join("data", "apollo.db"))
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
db.init_db(DB_PATH)


def _profile():
    return db.get_profile(DB_PATH)


def overview_page():
    st.header("Overview")
    st.caption("Your job-search pipeline at a glance.")
    jobs = db.list_jobs(DB_PATH)
    apps = db.list_applications(DB_PATH)
    profile = _profile()
    matches = []
    if profile and profile.get("resume_text"):
        matches = matcher.rank_jobs(profile, jobs)
    strong_matches = sum(1 for item in matches if item["score"] >= 70)
    submitted = sum(1 for app in apps if app["status"] in ("Applied", "Assessment", "Interview", "Offer"))
    pending = sum(1 for app in apps if app["status"] in ("Saved", "Shortlisted", "Prepared"))
    interviews = sum(1 for app in apps if app["status"] in ("Assessment", "Interview"))
    offers = sum(1 for app in apps if app["status"] == "Offer")
    rejections = sum(1 for app in apps if app["status"] == "Rejected")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jobs discovered", len(jobs))
    c2.metric("Strong matches", strong_matches)
    c3.metric("Applications prepared", sum(1 for app in apps if app["status"] in ("Prepared", "Applied", "Assessment", "Interview", "Offer")))
    c4.metric("Applications submitted", submitted)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pending", pending)
    c2.metric("Interviews / assessments", interviews)
    c3.metric("Rejections", rejections)
    c4.metric("Offers", offers)

    if apps:
        frame = pd.DataFrame(apps)
        left, right = st.columns(2)
        with left:
            st.subheader("Application status")
            st.bar_chart(frame["status"].value_counts())
        with right:
            st.subheader("Recent activity")
            for app in apps[:8]:
                title = html.escape(str(app["title"]))
                company = html.escape(str(app["company"]))
                status = html.escape(str(app["status"]))
                st.markdown(
                    f'<div class="apollo-card"><b>{title}</b><br>'
                    f'<span class="apollo-muted">{company} · {status}</span></div>',
                    unsafe_allow_html=True,
                )
    else:
        st.info("Add jobs and prepare applications to populate the dashboard.")


def discover_page():
    st.header("Discover Jobs")
    st.caption("Public-feed discovery uses original URLs and clearly identified sources.")
    tab_feed, tab_file, tab_manual = st.tabs(["Public feeds", "Import file", "Add manually"])

    with tab_feed:
        keyword = st.text_input("Search keywords", key="feed_keyword", placeholder="Python, data analyst, intern")
        location = st.text_input("Location filter", key="feed_location", placeholder="Remote, India")
        if st.button("Discover from public feeds", type="primary"):
            with st.spinner("Checking public feeds..."):
                found, errors = discover_public_jobs()
            if found:
                keyword_terms = [term.strip().lower() for term in keyword.split(",") if term.strip()]
                filtered = []
                for job in found:
                    haystack = f"{job['title']} {job['description']}".lower()
                    if keyword_terms and not any(term in haystack for term in keyword_terms):
                        continue
                    if location and location.lower() not in (job.get("location") or "").lower():
                        continue
                    filtered.append(job)
                added = 0
                for job in filtered:
                    if db.add_job(
                        DB_PATH, job["title"], job["company"], job["description"],
                        job["location"], job["url"], job["source"], job["source_id"],
                        job["job_type"], job["salary"],
                    ):
                        added += 1
                st.success(f"Added {added} new listing(s); duplicates were skipped.")
            for error in errors:
                st.warning(error)
            if not found:
                st.info("No listings were returned. Check your connection or try again later.")

    with tab_file:
        file = st.file_uploader("Listings CSV or JSON", type=["csv", "json"])
        if file and st.button("Import listings"):
            try:
                valid, skipped = job_import.parse_listings(file.name, file.getvalue())
            except ValueError as exc:
                st.error(f"Could not import listings: {exc}")
                valid, skipped = [], []
            added = sum(bool(db.add_job(DB_PATH, job["title"], job["company"], job["description"],
                                        job["location"], job["url"], "User import")) for job in valid)
            st.success(f"Added {added} new listing(s).")
            for message in skipped:
                st.warning(message)

    with tab_manual:
        with st.form("manual_job"):
            title = st.text_input("Job title")
            company = st.text_input("Company")
            location = st.text_input("Location")
            url = st.text_input("Original job URL")
            job_type = st.selectbox("Employment type", ["", "Full-time", "Internship", "Contract"])
            salary = st.text_input("Verified salary (optional)")
            description = st.text_area("Job description", height=220)
            submitted = st.form_submit_button("Save job", type="primary")
        if submitted:
            if not (title and company and description):
                st.error("Title, company and description are required.")
            else:
                job_id = db.add_job(DB_PATH, title, company, description, location, url, "Manual entry",
                                    "", job_type, salary)
                if job_id:
                    st.success("Job saved.")
                else:
                    st.warning("This listing is already saved.")

    st.subheader("Discovered and saved jobs")
    all_jobs = db.list_jobs(DB_PATH)
    if all_jobs:
        frame = pd.DataFrame(all_jobs)
        columns = [column for column in ("title", "company", "location", "job_type", "source", "url") if column in frame.columns]
        st.dataframe(frame[columns], use_container_width=True)
    else:
        st.info("No saved jobs yet.")


def resume_page():
    st.header("Resume Intelligence")
    upload = st.file_uploader("Upload PDF or DOCX resume", type=["pdf", "docx", "txt"])
    profile = _profile() or {}
    text = profile.get("resume_text", "")
    parsed = None
    if upload:
        try:
            text = resume_parser.extract_text(upload.name, upload.getvalue())
            parsed = analyse_resume(text)
            st.success("Resume parsed. Review and save detected facts.")
        except Exception as exc:
            st.error(f"Could not parse resume: {exc}")
            parsed = None
    if not text:
        st.info("Upload a resume or enter resume text to begin.")
        return

    analysis = parsed or analyse_resume(text)
    c1, c2, c3 = st.columns(3)
    c1.metric("Resume completeness", f"{analysis['completeness']}%")
    c2.metric("Detected skills", len(analysis["skills"]))
    c3.metric("Detected experience", f"{analysis['years_experience']:g} years")

    left, right = st.columns(2)
    with left:
        name = st.text_input("Full name", value=profile.get("name") or analysis["name"])
        skills = st.text_area("Skills", value=", ".join(analysis["skills"]), height=120)
        education = st.selectbox(
            "Highest education",
            ["", "bachelor", "master", "phd"],
            index=["", "bachelor", "master", "phd"].index(
                profile.get("education_level") or analysis["education"]
            ) if (profile.get("education_level") or analysis["education"]) in ["", "bachelor", "master", "phd"] else 0,
        )
        years = st.number_input("Confirmed years of experience", 0.0, 50.0,
                                float(profile.get("years_experience") or analysis["years_experience"]), 0.5)
    with right:
        st.subheader("Profile completeness")
        for label, passed in analysis["checks"].items():
            st.write(("✅" if passed else "⚠️") + " " + label.capitalize())
        st.subheader("Improvement suggestions")
        for suggestion in analysis["suggestions"]:
            st.write("• " + suggestion)

    resume_text = st.text_area("Resume text used for matching", text, height=220)
    if st.button("Save resume profile", type="primary"):
        skill_list = [item.strip() for item in skills.split(",") if item.strip()]
        db.save_profile(DB_PATH, name, resume_text, skill_list, education, years)
        db.save_resume(DB_PATH, upload.name if upload else "saved-profile.txt", resume_text, analysis)
        db.log_activity(DB_PATH, "resume_saved", f"Saved resume profile for {name or 'candidate'}")
        st.success("Resume profile and analysis saved.")


def matching_page():
    st.header("Job Matching")
    profile = _profile()
    all_jobs = db.list_jobs(DB_PATH)
    if not profile or not profile.get("resume_text"):
        st.warning("Save a resume profile before scoring jobs.")
        return
    if not all_jobs:
        st.warning("Discover or import jobs first.")
        return
    keyword = st.text_input("Filter title or keywords")
    location = st.text_input("Filter location")
    minimum = st.slider("Minimum score", 0, 100, 0)
    filtered = job_import.filter_jobs(all_jobs, keyword, location)
    ranked = [item for item in matcher.rank_jobs(profile, filtered) if item["score"] >= minimum]
    st.write(f"{len(ranked)} explainable match(es), highest score first.")
    for result in ranked:
        job = result["job"]
        with st.expander(f"{result['score']:0.1f} · {job['title']} · {job['company']}"):
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Skills", f"{result['components']['skills']:0.0%}")
            c2.metric("Text", f"{result['components']['similarity']:0.0%}")
            c3.metric("Education", f"{result['components']['education']:0.0%}")
            c4.metric("Experience", f"{result['components']['experience']:0.0%}")
            st.write("**Matching skills:** " + (", ".join(result["matched_skills"]) or "None found"))
            st.write("**Missing skills:** " + (", ".join(result["missing_skills"]) or "None found"))
            st.caption(result["evidence"])
            st.caption("Match scores indicate compatibility, not hiring likelihood.")
            db.save_match(DB_PATH, job["id"], result)
            if st.button("Prepare application", key=f"prepare_{job['id']}"):
                db.set_application(DB_PATH, job["id"], "Prepared", match_score=result["score"])
                db.log_activity(DB_PATH, "prepared", f"Prepared application for {job['title']} at {job['company']}")
                st.success("Application moved to Prepared.")


def resume_studio_page():
    st.header("Resume Studio")
    profile = _profile()
    all_jobs = db.list_jobs(DB_PATH)
    if not profile or not profile.get("resume_text"):
        st.warning("Save a resume profile first.")
        return
    if not all_jobs:
        st.warning("Add a job listing first.")
        return
    job = st.selectbox("Target job", all_jobs,
                       format_func=lambda item: f"{item['title']} at {item['company']}")
    text = st.text_area("Resume facts to reorganize", profile["resume_text"], height=220)
    result = matcher.score_job(profile, f"{job['title']} {job['description']}")
    draft = build_resume(profile, text, job, result["matched_skills"])
    draft = st.text_area("Tailored resume draft", draft, height=320)
    docx = export_resume_docx(profile, job, draft)
    st.download_button("Download tailored resume DOCX", docx,
                       file_name=f"apollo_resume_{job['company']}.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    if st.button("Save generated document"):
        db.save_document(DB_PATH, job["id"], "resume", draft)
        st.success("Resume draft saved.")


def cover_letter_page():
    st.header("Cover Letter Studio")
    profile = _profile()
    all_jobs = db.list_jobs(DB_PATH)
    if not profile or not profile.get("resume_text"):
        st.warning("Save a resume profile first.")
        return
    if not all_jobs:
        st.warning("Add a job listing first.")
        return
    job = st.selectbox("Target job", all_jobs, key="cover_job",
                       format_func=lambda item: f"{item['title']} at {job['company']}" if False else f"{item['title']} at {item['company']}")
    result = matcher.score_job(profile, f"{job['title']} {job['description']}")
    letter = tailor.build_cover_letter(profile, job, result["matched_skills"], result["missing_skills"])
    letter = st.text_area("Editable cover letter", letter, height=300)
    summary = tailor.build_summary(profile, job, result["matched_skills"])
    docx = tailor.export_docx(profile, job, summary, letter)
    st.download_button("Download cover letter DOCX", docx,
                       file_name=f"apollo_cover_letter_{job['company']}.docx",
                       mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    if st.button("Save cover letter"):
        db.save_document(DB_PATH, job["id"], "cover_letter", letter)
        db.set_application(DB_PATH, job["id"], "Prepared", match_score=result["score"],
                           cover_letter=letter)
        st.success("Cover letter saved.")


def applications_page():
    st.header("Applications")
    apps = db.list_applications(DB_PATH)
    all_jobs = db.list_jobs(DB_PATH)
    search = st.text_input("Search company or position")
    status_filter = st.multiselect("Status", db.VALID_STATUSES)
    shown = [
        app for app in apps
        if (not search or search.lower() in f"{app['title']} {app['company']}".lower())
        and (not status_filter or app["status"] in status_filter)
    ]
    if shown:
        st.dataframe(pd.DataFrame(shown), use_container_width=True)
    else:
        st.info("No applications match the current filters.")

    if all_jobs:
        st.subheader("Update application")
        job = st.selectbox("Job", all_jobs, key="app_job",
                           format_func=lambda item: f"{item['title']} at {item['company']}")
        existing = db.get_application(DB_PATH, job["id"]) or {}
        status_index = db.VALID_STATUSES.index(existing["status"]) if existing else 0
        status = st.selectbox("Status", db.VALID_STATUSES, index=status_index)
        application_date = st.date_input(
            "Application date",
            date.fromisoformat(existing["application_date"]) if existing.get("application_date") else date.today(),
        )
        follow_up = st.text_input("Follow-up date (YYYY-MM-DD)", existing.get("follow_up_date") or "")
        resume_version = st.text_input("Resume version", existing.get("resume_version") or "")
        notes = st.text_area("Notes", existing.get("notes") or "")
        if st.button("Save application", type="primary"):
            db.set_application(
                DB_PATH, job["id"], status, notes=notes,
                application_date=application_date.isoformat(),
                resume_version=resume_version, follow_up_date=follow_up,
                cover_letter=existing.get("cover_letter") or "",
            )
            db.log_activity(DB_PATH, "application_updated",
                            f"{status}: {job['title']} at {job['company']}")
            st.success("Application saved.")
        if existing and st.button("Delete this application record", type="secondary"):
            db.delete_application(DB_PATH, job["id"])
            db.log_activity(DB_PATH, "application_deleted",
                            f"Deleted application record for {job['title']} at {job['company']}")
            st.rerun()


def settings_page():
    st.header("Settings")
    st.write("APOLLO stores data locally in SQLite and does not submit applications.")
    st.code(DB_PATH)
    profile = _profile()
    st.subheader("Privacy")
    st.checkbox("Keep personal profile only on this machine", value=True, disabled=True)
    st.write("No API keys are required for current public feeds.")
    if profile:
        if st.button("Clear candidate profile"):
            db.save_profile(DB_PATH, "", "", [], "", 0)
            db.log_activity(DB_PATH, "profile_cleared", "Cleared candidate profile")
            st.success("Candidate profile cleared.")


PAGES = [
    ("Overview", overview_page),
    ("Discover Jobs", discover_page),
    ("Resume Intelligence", resume_page),
    ("Job Matching", matching_page),
    ("Resume Studio", resume_studio_page),
    ("Cover Letter Studio", cover_letter_page),
    ("Applications", applications_page),
    ("Settings", settings_page),
]


def run():
    apply_style()
    st.sidebar.title("APOLLO")
    st.sidebar.caption("Job discovery & application assistant")
    page_name = st.sidebar.radio("Navigation", [name for name, _ in PAGES])
    st.sidebar.divider()
    profile = _profile()
    st.sidebar.metric("Profile", "Complete" if profile and profile.get("resume_text") else "Not set")
    for name, page in PAGES:
        if name == page_name:
            page()
            break
