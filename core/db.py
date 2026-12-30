"""SQLite storage for APOLLO: candidate profile, job listings, and application tracker."""

import sqlite3
from contextlib import contextmanager
from datetime import date

VALID_STATUSES = [
    "Saved", "Shortlisted", "Prepared", "Applied", "Assessment",
    "Interview", "Rejected", "Offer", "Withdrawn",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    name TEXT,
    resume_text TEXT,
    skills TEXT,            -- comma-separated
    education_level TEXT,   -- e.g. 'bachelor', 'master', 'phd', or ''
    years_experience REAL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT,
    url TEXT,
    description TEXT NOT NULL,
    date_added TEXT NOT NULL,
    UNIQUE (title, company, url)
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    match_score REAL,
    notes TEXT,
    last_updated TEXT NOT NULL,
    UNIQUE (job_id)
);

CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL DEFAULT 1,
    filename TEXT NOT NULL,
    resume_text TEXT NOT NULL,
    analysis_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL DEFAULT 1,
    name TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'resume',
    UNIQUE(profile_id, name)
);

CREATE TABLE IF NOT EXISTS job_matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    score REAL NOT NULL,
    components_json TEXT,
    matched_skills TEXT,
    missing_skills TEXT,
    evidence TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(job_id)
);

CREATE TABLE IF NOT EXISTS generated_documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    document_type TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    activity_type TEXT NOT NULL,
    description TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


@contextmanager
def connect(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path):
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)
        _migrate_jobs(conn)
        _migrate_applications(conn)


def _columns(conn, table):
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def _migrate_jobs(conn):
    columns = _columns(conn, "jobs")
    migrations = {
        "source": "TEXT",
        "source_id": "TEXT",
        "job_type": "TEXT",
        "salary": "TEXT",
    }
    for name, definition in migrations.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE jobs ADD COLUMN {name} {definition}")


def _migrate_applications(conn):
    columns = _columns(conn, "applications")
    if "application_date" not in columns:
        conn.execute("ALTER TABLE applications ADD COLUMN application_date TEXT")
    if "resume_version" not in columns:
        conn.execute("ALTER TABLE applications ADD COLUMN resume_version TEXT")
    if "cover_letter" not in columns:
        conn.execute("ALTER TABLE applications ADD COLUMN cover_letter TEXT")
    if "follow_up_date" not in columns:
        conn.execute("ALTER TABLE applications ADD COLUMN follow_up_date TEXT")


# ---------- profile ----------

def save_profile(db_path, name, resume_text, skills, education_level, years_experience):
    skills_str = ", ".join(sorted({s.strip().lower() for s in skills if s.strip()}))
    with connect(db_path) as conn:
        conn.execute(
            """INSERT INTO profile (id, name, resume_text, skills, education_level, years_experience)
               VALUES (1, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 name=excluded.name, resume_text=excluded.resume_text, skills=excluded.skills,
                 education_level=excluded.education_level, years_experience=excluded.years_experience""",
            (name, resume_text, skills_str, education_level, years_experience),
        )


def get_profile(db_path):
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    if row is None:
        return None
    profile = dict(row)
    profile["skills"] = [s for s in (profile["skills"] or "").split(", ") if s]
    return profile


# ---------- jobs ----------

def add_job(db_path, title, company, description, location="", url="", source="", source_id="", job_type="", salary=""):
    """Insert a job. Returns the new id, or None if it is a duplicate."""
    with connect(db_path) as conn:
        cur = conn.execute(
            """INSERT OR IGNORE INTO jobs
               (title, company, location, url, description, date_added, source, source_id, job_type, salary)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (title.strip(), company.strip(), location.strip(), url.strip(),
             description.strip(), date.today().isoformat(), source.strip(), source_id.strip(),
             job_type.strip(), salary.strip()),
        )
        return cur.lastrowid if cur.rowcount else None


def list_jobs(db_path):
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY date_added DESC, id DESC").fetchall()
    return [dict(r) for r in rows]


def delete_job(db_path, job_id):
    with connect(db_path) as conn:
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))


# ---------- applications ----------

def set_application(db_path, job_id, status, match_score=None, notes=None, application_date=None,
                   resume_version=None, cover_letter=None, follow_up_date=None):
    if status not in VALID_STATUSES:
        raise ValueError(f"Unknown status: {status}")
    with connect(db_path) as conn:
        conn.execute(
            """INSERT INTO applications
               (job_id, status, match_score, notes, last_updated, application_date, resume_version,
                cover_letter, follow_up_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(job_id) DO UPDATE SET
                 status=excluded.status,
                 match_score=COALESCE(excluded.match_score, applications.match_score),
                 notes=COALESCE(excluded.notes, applications.notes), last_updated=excluded.last_updated,
                 application_date=COALESCE(excluded.application_date, applications.application_date),
                 resume_version=COALESCE(excluded.resume_version, applications.resume_version),
                 cover_letter=COALESCE(excluded.cover_letter, applications.cover_letter),
                 follow_up_date=COALESCE(excluded.follow_up_date, applications.follow_up_date)""",
            (job_id, status, match_score, notes, date.today().isoformat(),
             application_date or (date.today().isoformat() if status == "Applied" else None),
             resume_version, cover_letter, follow_up_date),
        )


def list_applications(db_path):
    with connect(db_path) as conn:
        rows = conn.execute(
            """SELECT a.*, j.title, j.company, j.location, j.url
               FROM applications a JOIN jobs j ON j.id = a.job_id
               ORDER BY a.last_updated DESC, a.id DESC"""
        ).fetchall()
    return [dict(r) for r in rows]


def get_application(db_path, job_id):
    with connect(db_path) as conn:
        row = conn.execute("SELECT * FROM applications WHERE job_id = ?", (job_id,)).fetchone()
    return dict(row) if row else None


def delete_application(db_path, job_id):
    with connect(db_path) as conn:
        conn.execute("DELETE FROM applications WHERE job_id = ?", (job_id,))


# ---------- generated records ----------

def save_resume(db_path, filename, resume_text, analysis=None):
    import json
    with connect(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO resumes (profile_id, filename, resume_text, analysis_json, created_at)
               VALUES (1, ?, ?, ?, ?)""",
            (filename, resume_text, json.dumps(analysis or {}), date.today().isoformat()),
        )
        return cur.lastrowid


def save_match(db_path, job_id, score_result):
    import json
    with connect(db_path) as conn:
        conn.execute(
            """INSERT INTO job_matches
               (job_id, score, components_json, matched_skills, missing_skills, evidence, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(job_id) DO UPDATE SET
                 score=excluded.score, components_json=excluded.components_json,
                 matched_skills=excluded.matched_skills, missing_skills=excluded.missing_skills,
                 evidence=excluded.evidence, created_at=excluded.created_at""",
            (job_id, score_result["score"], json.dumps(score_result["components"]),
             ", ".join(score_result["matched_skills"]),
             ", ".join(score_result["missing_skills"]),
             score_result.get("evidence", ""), date.today().isoformat()),
        )


def save_document(db_path, job_id, document_type, content):
    with connect(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO generated_documents (job_id, document_type, content, created_at)
               VALUES (?, ?, ?, ?)""",
            (job_id, document_type, content, date.today().isoformat()),
        )
        return cur.lastrowid


def log_activity(db_path, activity_type, description):
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO activity_log (activity_type, description, created_at) VALUES (?, ?, ?)",
            (activity_type, description, date.today().isoformat()),
        )


def list_activity(db_path, limit=20):
    with connect(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM activity_log ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]
