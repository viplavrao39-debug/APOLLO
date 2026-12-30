"""Extract text, skills, education level, and years of experience from a resume."""

import io
import re

import pymupdf as fitz  # PyMuPDF
from docx import Document

from core.config import EDUCATION_LEVELS, SKILL_VOCABULARY


def extract_text(filename, data):
    """Return plain text from a PDF or DOCX file given its bytes."""
    name = filename.lower()
    if name.endswith(".pdf"):
        with fitz.open(stream=data, filetype="pdf") as pdf:
            return "\n".join(page.get_text() for page in pdf)
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" ".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    raise ValueError("Supported formats: .pdf, .docx, .txt")


def extract_skills(text):
    """Find known skills in text. Matches whole words and phrases, case-insensitively."""
    found = set()
    lowered = text.lower()
    for skill in SKILL_VOCABULARY:
        pattern = r"(?<![a-z0-9+#])" + re.escape(skill) + r"(?![a-z0-9+#])"
        if re.search(pattern, lowered):
            found.add(skill)
    return sorted(found)


def extract_education_level(text):
    """Return the highest education level found: 'phd', 'master', 'bachelor', or ''."""
    lowered = text.lower()
    best = ""
    best_rank = -1
    for level, (rank, keywords) in EDUCATION_LEVELS.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", lowered) and rank > best_rank:
                best, best_rank = level, rank
    return best


def extract_years_experience(text):
    """Estimate years of experience from phrases like '3 years of experience' or '2+ yrs'.

    Returns the largest stated figure, since a resume often mentions several durations.
    Returns 0.0 when nothing is stated. This is an estimate, so the user should confirm it.
    """
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b", text.lower())
    values = [float(m) for m in matches if float(m) <= 50]
    return max(values) if values else 0.0
