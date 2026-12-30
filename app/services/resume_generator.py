"""Generate a factual resume draft from existing resume information."""

import io

from docx import Document
from docx.shared import Pt


def build_resume(profile, resume_text, job, matched_skills):
    name = profile.get("name") or "[Your Name]"
    lines = [
        name,
        f"Target role: {job['title']} at {job['company']}",
        "",
        "PROFESSIONAL SUMMARY",
        f"Candidate with relevant experience in {', '.join(matched_skills[:8]) or 'the stated field'}.",
        "",
        "SKILLS",
        ", ".join(profile.get("skills", [])),
        "",
        "EXPERIENCE AND PROJECTS",
    ]
    paragraphs = [line for line in resume_text.splitlines() if line.strip()]
    lines.extend(paragraphs)
    lines += [
        "",
        "Review note: Preserve only accurate facts. Edit or remove any placeholder or unsupported wording.",
    ]
    return "\n".join(lines)


def export_resume_docx(profile, job, resume_text):
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)

    doc.add_heading(profile.get("name") or "Candidate", level=1)
    doc.add_paragraph(f"Tailored draft for: {job['title']} at {job['company']}")
    doc.add_heading("Professional Summary", level=2)
    for paragraph in resume_text.splitlines():
        if paragraph.strip():
            doc.add_paragraph(paragraph.strip())
    doc.add_heading("Resume review note", level=2)
    doc.add_paragraph(
        "This draft preserves the supplied resume facts. Review every line and remove any statement "
        "that is not accurate before submitting."
    )
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
