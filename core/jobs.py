"""Job discovery without paid APIs or scraping.

APOLLO finds jobs from files you provide (CSV or JSON exports you download yourself,
or listings you paste in) and from manual entry. Scraping job sites is left out on purpose,
since most sites forbid it in their terms of use.
"""

import csv
import io
import json

REQUIRED_FIELDS = ["title", "company", "description"]
OPTIONAL_FIELDS = ["location", "url"]


def _clean_record(record):
    if not isinstance(record, dict):
        return None, "listing is not a JSON object"
    missing = [f for f in REQUIRED_FIELDS if not str(record.get(f, "")).strip()]
    if missing:
        return None, f"missing {', '.join(missing)}"
    return {
        "title": str(record["title"]).strip(),
        "company": str(record["company"]).strip(),
        "description": str(record["description"]).strip(),
        "location": str(record.get("location", "") or "").strip(),
        "url": str(record.get("url", "") or "").strip(),
    }, None


def parse_listings(filename, data):
    """Return (valid_records, skipped_messages) from CSV or JSON bytes."""
    name = filename.lower()
    if name.endswith(".csv"):
        reader = csv.DictReader(io.StringIO(data.decode("utf-8", errors="ignore")))
        raw = list(reader)
    elif name.endswith(".json"):
        try:
            raw = json.loads(data.decode("utf-8", errors="ignore"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON: {exc.msg}") from exc
        if isinstance(raw, dict):
            raw = [raw]
        elif not isinstance(raw, list):
            raise ValueError("JSON listings must be an array or object")
    else:
        raise ValueError("Supported formats: .csv, .json")

    valid, skipped = [], []
    for index, record in enumerate(raw, start=1):
        clean, problem = _clean_record(record)
        if clean:
            valid.append(clean)
        else:
            skipped.append(f"Row {index}: {problem}")
    return valid, skipped


def filter_jobs(jobs, keywords="", location=""):
    """Keep jobs whose title or description mentions any keyword and whose location matches."""
    keyword_list = [k.strip().lower() for k in keywords.split(",") if k.strip()]
    location = location.strip().lower()
    result = []
    for job in jobs:
        haystack = f"{job['title']} {job['description']}".lower()
        if keyword_list and not any(k in haystack for k in keyword_list):
            continue
        if location and location not in (job.get("location") or "").lower():
            continue
        result.append(job)
    return result
