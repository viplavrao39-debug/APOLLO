"""Score how well a candidate profile fits a job description.

Score = 100 * (0.50 * skills + 0.25 * similarity + 0.15 * education + 0.10 * experience)
Each component is between 0 and 1. Weights live in core/config.py.
"""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.config import EDUCATION_LEVELS, SCORE_WEIGHTS
from core.resume_parser import extract_education_level, extract_skills, extract_years_experience


def _skill_score(candidate_skills, job_text):
    required = extract_skills(job_text)
    if not required:
        # The job names no known skills, so there is nothing to compare. Stay neutral.
        return 0.5, [], []
    have = set(candidate_skills)
    matched = [s for s in required if s in have]
    missing = [s for s in required if s not in have]
    return len(matched) / len(required), matched, missing


def _similarity_score(resume_text, job_text):
    if not resume_text.strip() or not job_text.strip():
        return 0.0
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        vectors = vectorizer.fit_transform([resume_text, job_text])
        return float(cosine_similarity(vectors[0], vectors[1])[0][0])
    except ValueError:
        return 0.0


def _education_score(candidate_level, job_text):
    required_level = extract_education_level(job_text)
    if not required_level:
        return 1.0
    cand_rank = EDUCATION_LEVELS[candidate_level][0] if candidate_level else 0
    req_rank = EDUCATION_LEVELS[required_level][0]
    if cand_rank >= req_rank:
        return 1.0
    if cand_rank == req_rank - 1:
        return 0.5
    return 0.0


def _experience_score(candidate_years, job_text):
    required_years = extract_years_experience(job_text)
    if required_years <= 0:
        return 1.0
    safe_years = max(float(candidate_years or 0), 0.0)
    return min(safe_years / required_years, 1.0)


def score_job(profile, job_text):
    """Return a dict with the total score (0-100), each component, and skill gaps."""
    skill, matched, missing = _skill_score(profile["skills"], job_text)
    components = {
        "skills": skill,
        "similarity": _similarity_score(profile["resume_text"] or "", job_text),
        "education": _education_score(profile.get("education_level") or "", job_text),
        "experience": _experience_score(float(profile.get("years_experience") or 0), job_text),
    }
    total = sum(SCORE_WEIGHTS[k] * components[k] for k in SCORE_WEIGHTS)
    evidence = []
    resume_text = profile.get("resume_text") or ""
    for skill in matched[:5]:
        evidence.append(f"Resume/profile includes {skill}")
    for skill in missing[:5]:
        evidence.append(f"Job asks for {skill}; not found in the saved profile")
    if resume_text:
        evidence.append("Text similarity uses TF-IDF over the saved resume and full job description")
    return {
        "score": round(100 * total, 1),
        "components": {k: round(v, 3) for k, v in components.items()},
        "matched_skills": matched,
        "missing_skills": missing,
        "evidence": " | ".join(evidence),
    }


def rank_jobs(profile, jobs):
    """Score every job and return them sorted best first. Each result includes the job dict."""
    results = []
    for job in jobs:
        text = f"{job['title']}\n{job['description']}"
        result = score_job(profile, text)
        result["job"] = job
        results.append(result)
    results.sort(key=lambda r: r["score"], reverse=True)
    return results
