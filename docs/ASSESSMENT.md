# APOLLO Workspace Assessment

## Existing assets

- `apollo-job-tracker.zip` contains a working Streamlit MVP with SQLite, resume parsing,
  job matching, application tracking, DOCX generation, and 15 pytest tests.
- The workspace has already extracted that MVP into the repository root.
- Git origin is connected to `https://github.com/viplavrao39-debug/APOLLO`.
- The current branch is `main`.
- Existing source is useful and will be preserved rather than replaced.

## Reused components

- `core/resume_parser.py`: PDF, DOCX, TXT extraction and basic profile detection.
- `core/matcher.py`: explainable weighted matching.
- `core/tailor.py`: factual summary, cover-letter and DOCX drafting.
- `core/db.py`: SQLite profile, job and application storage.
- `core/jobs.py`: CSV/JSON import and local filtering.
- `tests/test_core.py`: baseline regression coverage.

## Required improvements

- Public discovery is needed through permitted feeds rather than invented listings.
- The UI needs a cohesive SaaS dashboard and the eight requested navigation areas.
- Resume profiles need completeness and formatting analysis.
- Application records need follow-up dates and richer filtering.
- Document generation needs a dedicated resume-studio workflow.
- Database schema and source tracking need migration-safe extensions.
- The repository needs professional setup, environment and architecture documentation.

## Compatibility decisions

- Python 3.11+ remains the target; the current environment uses Python 3.12.
- Streamlit remains the lightweight UI framework.
- SQLite remains the local database.
- scikit-learn is retained for explainable TF-IDF matching.
- Requests and BeautifulSoup4 are added only for permitted public feed discovery.
- python-dotenv is added for optional local configuration.

## Safety and scope

APOLLO does not scrape restricted sites or submit applications. Discovery uses public
feeds and original source URLs. Tailored documents use only user-provided resume facts;
unknown achievements remain placeholders for the user to edit.
