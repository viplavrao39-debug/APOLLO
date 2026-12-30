"""Resume completeness and formatting analysis."""

import re

from core.config import SKILL_VOCABULARY
from core.resume_parser import extract_education_level, extract_skills, extract_years_experience


EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d[\d\-\s().]{8,}\d)")


def analyse_resume(text):
    skills = extract_skills(text)
    name_lines = [line.strip() for line in text.splitlines() if line.strip()]
    name = name_lines[0][:80] if name_lines else ""
    email_match = EMAIL_RE.search(text)
    phone_match = PHONE_RE.search(text)
    lower = text.lower()

    checks = {
        "contact details": bool(email_match or phone_match),
        "education": bool(extract_education_level(text)),
        "skills": bool(skills),
        "experience": bool(re.search(r"\b(experience|work|employment)\b", lower)),
        "projects": bool(re.search(r"\b(project|built|developed|created)\b", lower)),
        "certifications": bool(re.search(r"\b(certification|certified|certificate)\b", lower)),
    }
    completeness = round(100 * sum(checks.values()) / len(checks))
    suggestions = [label.capitalize() + " section is missing or unclear."
                   for label, passed in checks.items() if not passed]
    if len(text.split()) < 180:
        suggestions.append("Resume appears short; add concise, quantified achievements.")
    if not re.search(r"\d+%|\d+\s*(?:users|clients|requests|projects|seconds|days|months|years)", lower):
        suggestions.append("Add measurable results where they are accurate.")

    return {
        "name": name,
        "email": email_match.group(0) if email_match else "",
        "phone": phone_match.group(0).strip() if phone_match else "",
        "education": extract_education_level(text),
        "skills": skills,
        "years_experience": extract_years_experience(text),
        "completeness": completeness,
        "checks": checks,
        "suggestions": suggestions,
        "known_vocabulary_count": len(SKILL_VOCABULARY),
    }
