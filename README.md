# APOLLO: AI-Powered Job Discovery and Application Assistant

APOLLO is a local-first job-search workspace for discovering roles, analysing resume
compatibility, preparing application documents and tracking an application pipeline.
It uses Streamlit, SQLite and free local processing with no mandatory paid APIs.

**Design principle:** APOLLO never submits an application or bypasses website controls.
The user reviews every match and makes every submission.

## Features

- **Resume intelligence:** reads PDF, DOCX, and TXT resumes with PyMuPDF and python-docx, then extracts skills, the highest education level, and years of experience.
- **Job discovery:** uses permitted public Remotive and Arbeitnow feeds, plus CSV/JSON imports and manual entry. Every listing retains its original URL and source.
- **Job matching:** scores each job from 0 to 100 using a weighted formula (below). Each score shows its components and the skills the candidate is missing.
- **Application materials:** drafts a tailored summary and cover letter from the saved profile and the job description, then exports a DOCX file. Drafts use only facts the user provided.
- **Application tracker:** tracks Saved through Offer, plus assessments, follow-up dates, notes and resume versions.
- **Dashboard:** shows jobs, strong matches, applications prepared/submitted, pending work, interviews, rejections and offers.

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

Python 3.11+ · Streamlit · SQLite · PyMuPDF · python-docx · scikit-learn · pandas · requests · pytest

## Project structure

```
APOLLO/
├── app.py                 Streamlit entry point
├── app/
│   ├── main.py            Eight-page SaaS application
│   ├── components/        Shared styling
│   └── services/          Discovery and resume analysis
├── core/
│   ├── config.py          Score weights, skill vocabulary, education levels
│   ├── db.py              SQLite schema and queries
│   ├── resume_parser.py   Resume text, skill, education, and experience extraction
│   ├── matcher.py         Weighted job scoring and ranking
│   ├── tailor.py          Summary, cover letter, and DOCX export
│   └── jobs.py            Listing import and filtering
├── tests/test_core.py     Core regression tests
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
