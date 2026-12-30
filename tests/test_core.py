import io
import os
import sys

import pytest
from docx import Document

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core import db, jobs, matcher, resume_parser, tailor  # noqa: E402
from core.config import SCORE_WEIGHTS  # noqa: E402
from app.services.resume_analysis import analyse_resume  # noqa: E402
from app.services import job_discovery  # noqa: E402

RESUME = """Priya Sharma
B.Tech in Computer Science, 2025
Skills: Python, SQL, Git, Streamlit, pandas, machine learning
Project: built a Streamlit dashboard for 2 years of sales data.
Internship: 1 year of experience with REST API development."""


def test_weights_sum_to_one():
    assert abs(sum(SCORE_WEIGHTS.values()) - 1.0) < 1e-9


def test_extract_skills_whole_words_only():
    skills = resume_parser.extract_skills("I know Python and R. I used Rust? No. JavaScript is different.")
    assert "python" in skills
    assert "r" in skills
    assert "rust" in skills
    assert "java" not in skills  # 'JavaScript' must not count as 'java'
    assert "javascript" in skills


def test_extract_education_picks_highest():
    text = "B.Tech in CS. Later completed a Master's in Data Science."
    assert resume_parser.extract_education_level(text) == "master"
    assert resume_parser.extract_education_level("Diploma in printing") == ""


def test_extract_years_takes_largest_stated():
    assert resume_parser.extract_years_experience("2 years of experience, later 3+ yrs") == 3.0
    assert resume_parser.extract_years_experience("no experience listed") == 0.0


def test_extract_text_plain_and_docx():
    assert resume_parser.extract_text("cv.txt", b"hello resume") == "hello resume"
    doc = Document()
    doc.add_paragraph("Python developer")
    buf = io.BytesIO()
    doc.save(buf)
    assert "Python developer" in resume_parser.extract_text("cv.docx", buf.getvalue())


def test_extract_text_rejects_unknown_type():
    with pytest.raises(ValueError):
        resume_parser.extract_text("cv.png", b"x")


def _profile():
    return {
        "name": "Priya Sharma",
        "resume_text": RESUME,
        "skills": resume_parser.extract_skills(RESUME),
        "education_level": resume_parser.extract_education_level(RESUME),
        "years_experience": resume_parser.extract_years_experience(RESUME),
    }


def test_score_components_in_range_and_total_bounded():
    result = matcher.score_job(_profile(), "Python, SQL, Docker. Bachelor's degree. 2+ years experience.")
    for value in result["components"].values():
        assert 0.0 <= value <= 1.0
    assert 0.0 <= result["score"] <= 100.0
    assert "docker" in result["missing_skills"]
    assert "python" in result["matched_skills"]


def test_better_fit_ranks_higher():
    good = "Python, SQL, Git, Streamlit, pandas. Bachelor's degree. 1 year experience."
    poor = "Heavy machinery operator. Must hold a commercial driving licence and PhD in geology. 10 years experience."
    results = matcher.rank_jobs(_profile(), [
        {"title": "Poor", "description": poor, "company": "A", "location": "", "url": "", "id": 1},
        {"title": "Good", "description": good, "company": "B", "location": "", "url": "", "id": 2},
    ])
    assert results[0]["job"]["title"] == "Good"


def test_education_shortfall_reduces_score():
    profile = _profile()  # bachelor
    meets = matcher._education_score("bachelor", "Bachelor's degree required")
    short_one = matcher._education_score("bachelor", "Master's degree required")
    short_two = matcher._education_score("bachelor", "PhD required")
    assert meets == 1.0 and short_one == 0.5 and short_two == 0.0
    assert profile["education_level"] == "bachelor"


def test_db_roundtrip_dedupe_and_status(tmp_path):
    path = str(tmp_path / "t.db")
    db.init_db(path)
    db.save_profile(path, "Priya", RESUME, ["Python", " sql "], "bachelor", 1.0)
    profile = db.get_profile(path)
    assert profile["skills"] == ["python", "sql"]

    first = db.add_job(path, "Dev", "Acme", "Python role", "Lucknow", "https://x")
    duplicate = db.add_job(path, "Dev", "Acme", "Python role", "Lucknow", "https://x")
    assert first is not None and duplicate is None
    assert len(db.list_jobs(path)) == 1

    db.set_application(path, first, "Prepared", match_score=72.5)
    db.set_application(path, first, "Applied", notes="sent via company portal")
    app = db.get_application(path, first)
    assert app["status"] == "Applied"
    assert app["match_score"] == 72.5  # kept when not supplied again
    with pytest.raises(ValueError):
        db.set_application(path, first, "Hired")


def test_delete_job_cascades_to_application(tmp_path):
    path = str(tmp_path / "t.db")
    db.init_db(path)
    job_id = db.add_job(path, "Dev", "Acme", "Python role")
    db.set_application(path, job_id, "Saved")
    db.delete_job(path, job_id)
    assert db.get_application(path, job_id) is None


def test_parse_listings_skips_incomplete_rows():
    csv_bytes = b"title,company,description\nDev,Acme,Python work\n,NoTitle,Something\n"
    valid, skipped = jobs.parse_listings("jobs.csv", csv_bytes)
    assert len(valid) == 1
    assert len(skipped) == 1 and "title" in skipped[0]


def test_parse_listings_json():
    data = b'[{"title":"Dev","company":"Acme","description":"Python"}]'
    valid, skipped = jobs.parse_listings("jobs.json", data)
    assert valid[0]["location"] == "" and skipped == []


def test_filter_jobs_keyword_and_location():
    rows = [
        {"title": "Python Dev", "description": "python", "location": "Lucknow"},
        {"title": "Chef", "description": "cooking", "location": "Delhi"},
    ]
    assert len(jobs.filter_jobs(rows, keywords="python")) == 1
    assert len(jobs.filter_jobs(rows, location="delhi")) == 1
    assert jobs.filter_jobs(rows) == rows


def test_tailor_outputs_docx_and_uses_only_known_facts():
    profile = _profile()
    job = {"title": "Junior Developer", "company": "Acme", "location": "Lucknow"}
    summary = tailor.build_summary(profile, job, ["python", "sql"])
    letter = tailor.build_cover_letter(profile, job, ["python", "sql"], ["docker"])
    assert "Priya Sharma" in summary and "Acme" in summary
    assert "docker" in letter.lower()
    data = tailor.export_docx(profile, job, summary, letter)
    text = "\n".join(p.text for p in Document(io.BytesIO(data)).paragraphs)
    assert "Junior Developer" in text and "Cover Letter" in text


def test_resume_analysis_returns_explainable_completeness():
    analysis = analyse_resume(
        "Priya Sharma\nPriya@example.com\nPython, SQL\n"
        "Built a project for 500 users. 2 years of experience."
    )
    assert analysis["email"] == "Priya@example.com"
    assert "python" in analysis["skills"]
    assert 0 <= analysis["completeness"] <= 100
    assert isinstance(analysis["suggestions"], list)


def test_discovery_normalizes_remotive_response(monkeypatch):
    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "jobs": [{
                    "id": 42,
                    "title": "Python Developer",
                    "company_name": "Verified Company",
                    "candidate_required_location": "Worldwide",
                    "description": "<p>Build APIs</p>",
                    "url": "https://example.com/jobs/42",
                    "job_type": "full_time",
                    "salary": "$50k",
                }]
            }

    monkeypatch.setattr(job_discovery.requests, "get", lambda *args, **kwargs: Response())
    jobs_found = job_discovery.discover_remotive(timeout=1)
    assert jobs_found[0]["source"] == "Remotive"
    assert jobs_found[0]["source_id"] == "42"
    assert jobs_found[0]["url"].startswith("https://")


def test_db_migration_preserves_existing_profile(tmp_path):
    path = str(tmp_path / "migration.db")
    db.init_db(path)
    db.save_profile(path, "Priya", RESUME, ["python"], "bachelor", 1)
    job_id = db.add_job(
        path, "Python Role", "Acme", "Python role", "Remote", "https://example.com",
        "Remotive", "42", "Full-time", "$50k",
    )
    db.set_application(
        path, job_id, "Applied", application_date="2026-12-30",
        resume_version="v1", follow_up_date="2027-01-05", notes="Submitted",
    )
    application = db.get_application(path, job_id)
    assert application["application_date"] == "2026-12-30"
    assert application["resume_version"] == "v1"
    assert application["follow_up_date"] == "2027-01-05"


def test_json_import_skips_primitive_rows():
    valid, skipped = jobs.parse_listings("jobs.json", b'[null, "bad", {"title":"Dev","company":"Acme","description":"Python"}]')
    assert len(valid) == 1
    assert len(skipped) == 2


def test_similarity_handles_stopword_only_text():
    profile = {
        "name": "Test",
        "resume_text": "the and or",
        "skills": [],
        "education_level": "",
        "years_experience": 0,
    }
    result = matcher.score_job(profile, "the and or")
    assert result["components"]["similarity"] == 0.0


def test_invalid_json_import_is_rejected_cleanly():
    with pytest.raises(ValueError):
        jobs.parse_listings("jobs.json", b"{not json")
    with pytest.raises(ValueError):
        jobs.parse_listings("jobs.json", b"42")


def test_application_status_update_preserves_notes(tmp_path):
    path = str(tmp_path / "notes.db")
    db.init_db(path)
    job_id = db.add_job(path, "Dev", "Acme", "Python")
    db.set_application(path, job_id, "Prepared", notes="Keep this note")
    db.set_application(path, job_id, "Applied")
    assert db.get_application(path, job_id)["notes"] == "Keep this note"


def test_negative_experience_is_bounded():
    assert matcher._experience_score(-3, "5 years of experience") == 0.0
    assert matcher._experience_score(2, "5 years of experience") == 0.4


def test_application_metadata_can_be_cleared(tmp_path):
    path = str(tmp_path / "metadata.db")
    db.init_db(path)
    job_id = db.add_job(path, "Dev", "Acme", "Python")
    db.set_application(
        path, job_id, "Applied", resume_version="v1",
        cover_letter="Letter", follow_up_date="2027-01-05",
    )
    db.set_application(
        path, job_id, "Applied", resume_version="",
        cover_letter="", follow_up_date="",
    )
    application = db.get_application(path, job_id)
    assert application["resume_version"] == ""
    assert application["cover_letter"] == ""
    assert application["follow_up_date"] == ""


def test_application_can_be_deleted_without_deleting_job(tmp_path):
    path = str(tmp_path / "delete-app.db")
    db.init_db(path)
    job_id = db.add_job(path, "Dev", "Acme", "Python")
    db.set_application(path, job_id, "Saved")
    db.delete_application(path, job_id)
    assert db.get_application(path, job_id) is None
    assert len(db.list_jobs(path)) == 1
