"""Draft a tailored summary and cover letter for one job, then export them as DOCX.

Every claim comes from the saved profile or the job description. Nothing is invented.
The user reviews and edits the output before using it.
"""

import io

from docx import Document
from docx.shared import Pt



def _level_label(level):
    return {"phd": "PhD", "master": "Master's", "bachelor": "Bachelor's"}.get(level, "")


def _join(items):
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]


def build_summary(profile, job, matched_skills):
    """A 2-3 sentence professional summary aimed at this job."""
    name = profile.get("name") or "The candidate"
    years = float(profile.get("years_experience") or 0)
    level = _level_label(profile.get("education_level") or "")
    skills = matched_skills[:6]

    first = f"{name} is an early-career professional"
    if years > 0:
        first = f"{name} brings {years:g}+ years of hands-on experience"
    if level:
        first += f" with a {level} degree"
    first += f", applying for the {job['title']} role at {job['company']}."

    if skills:
        second = f"Relevant strengths include {_join(skills)}, which match the core requirements in the job description."
    else:
        second = "Relevant background is outlined below, mapped to the requirements in the job description."
    return f"{first} {second}"


def build_cover_letter(profile, job, matched_skills, missing_skills):
    """A plain-text cover letter draft. Gaps are not claimed. The user adds real examples."""
    name = profile.get("name") or "[Your Name]"
    skills_line = _join(matched_skills[:6]) or "[list your relevant skills]"
    lines = [
        f"Dear Hiring Manager at {job['company']},",
        "",
        f"I am writing to apply for the {job['title']} position. My background includes {skills_line}, "
        f"which align with the responsibilities described in your posting.",
        "",
        "[Add one or two specific projects or results here that show these skills in use.]",
        "",
    ]
    if missing_skills:
        lines += [
            f"I am also actively building my knowledge of {_join(missing_skills[:3])}, "
            "and I would welcome the chance to discuss how I can contribute.",
            "",
        ]
    lines += [
        "Thank you for your consideration.",
        "",
        "Sincerely,",
        name,
    ]
    return "\n".join(lines)


def export_docx(profile, job, summary, cover_letter):
    """Return DOCX bytes containing the tailored summary and cover letter."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    doc.add_heading(profile.get("name") or "Candidate", level=1)
    doc.add_paragraph(f"Prepared for: {job['title']} at {job['company']}")
    if job.get("location"):
        doc.add_paragraph(f"Location: {job['location']}")

    doc.add_heading("Professional Summary", level=2)
    doc.add_paragraph(summary)

    doc.add_heading("Cover Letter (draft, review before use)", level=2)
    for block in cover_letter.split("\n"):
        doc.add_paragraph(block)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
