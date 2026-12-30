# APOLLO: AI-Assisted Job Discovery and Application Tracker

APOLLO helps a job seeker find relevant roles, measure how well their resume fits each one, prepare tailored application materials, and track every application. It is built with Python and Streamlit, uses SQLite for storage, and runs entirely on the user's machine with no paid APIs.

**Design principle:** APOLLO never submits an application. It prepares materials and records progress. The user reviews every match and makes every submission.

## Features

- **Resume intelligence:** reads PDF, DOCX, and TXT resumes with PyMuPDF and python-docx, then extracts skills, the highest education level, and years of experience.
- **Job import:** loads listings from CSV or JSON files the user downloads, or from manual entry. Invalid rows are reported, not silently dropped.
- **Job matching:** scores each job from 0 to 100 using a weighted formula (below). Each score shows its components and the skills the candidate is missing.
- **Application materials:** drafts a tailored summary and cover letter from the saved profile and the job description, then exports a DOCX file. Drafts use only facts the user provided.
- **Application tracker:** statuses from Saved to Offer, with notes and match scores saved in SQLite.
- **Dashboard:** counts of jobs and applications, a status breakdown, and average match score by status.

## How the match score works

Each job receives a score from 0 to 100:

| Component | Weight | What it measures |
|---|---|---|
| Skills | 50% | Share of the skills named in the job that appear in the candidate's profile |
| Text similarity | 25% | TF-IDF cosine similarity between the resume and the job description |
| Education | 15% | Whether the candidate's education meets the level the job asks for |
| Experience | 10% | Candidate's years of experience against the years the job asks for |

Weights are in `core/config.py` and can be changed. Skills carry the most weight because they are the most direct signal of fit. If a job names no known skills, the skills component is set to a neutral 0.5 rather than 0, so the job is not penalized for missing vocabulary.

## Tech stack

Python 3.12 · Streamlit · SQLite · PyMuPDF · python-docx · scikit-learn · pandas · pytest

## Project structure

```
apollo/
├── app.py                 Streamlit interface (five pages)
├── core/
│   ├── config.py          Score weights, skill vocabulary, education levels
│   ├── db.py              SQLite schema and queries
│   ├── resume_parser.py   Resume text, skill, education, and experience extraction
│   ├── matcher.py         Weighted job scoring and ranking
│   ├── tailor.py          Summary, cover letter, and DOCX export
│   └── jobs.py            Listing import and filtering
├── tests/test_core.py     15 unit tests
└── sample_data/           Example job listings for a first run
```

## Setup

Requires Python 3.10 or newer.

```bash
git clone https://github.com/<your-username>/apollo-job-tracker.git
cd apollo-job-tracker
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

On first run, go to **Profile** and upload your resume, then **Jobs** > **Import file** and choose `sample_data/jobs_sample.csv` to try the app.

## Running the tests

```bash
pytest -q
```

The tests cover skill and education extraction, PDF and DOCX reading, score bounds and ranking order, duplicate handling, status validation, cascading deletes, listing import, and DOCX export.

## Known limitations

- Skill matching uses a fixed vocabulary in `core/config.py`. Skills outside that list are ignored unless added.
- Years of experience are estimated from phrases such as "3 years". The user should confirm the value on the Profile page.
- Job discovery uses files the user provides. The app does not scrape job sites.
- Cover letters are drafts. They include placeholders for real examples, and the user should edit them before sending.

## Roadmap

- Expand the skill vocabulary and support custom skill lists.
- Add resume versions per target role.
- Add reminders for follow-ups on applications with no response.

## License

MIT. See `LICENSE`.
