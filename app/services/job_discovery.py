"""Permitted public job feed discovery."""

from __future__ import annotations

import requests


REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
ARBEITNOW_URL = "https://arbeitnow.com/api/job-board-api"


def _clean_location(*values):
    for value in values:
        if value:
            return str(value).strip()
    return ""


def discover_remotive(timeout=15):
    response = requests.get(REMOTIVE_URL, params={"limit": 100}, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Remotive feed returned an invalid top-level response")
    items = payload.get("jobs", [])
    if not isinstance(items, list):
        raise ValueError("Remotive feed returned an invalid jobs list")
    jobs = []
    for item in items:
        if not isinstance(item, dict):
            continue
        jobs.append({
            "title": str(item.get("title") or "").strip(),
            "company": str(item.get("company_name") or "").strip(),
            "location": _clean_location(item.get("candidate_required_location")),
            "description": str(item.get("description") or ""),
            "url": str(item.get("url") or ""),
            "source": "Remotive",
            "source_id": str(item.get("id", "")),
            "job_type": str(item.get("job_type") or ""),
            "salary": str(item.get("salary") or ""),
        })
    return [job for job in jobs if job["title"] and job["company"] and job["url"]]


def discover_arbeitnow(timeout=15):
    response = requests.get(ARBEITNOW_URL, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Arbeitnow feed returned an invalid top-level response")
    items = payload.get("data", [])
    if not isinstance(items, list):
        raise ValueError("Arbeitnow feed returned an invalid jobs list")
    jobs = []
    for item in items:
        if not isinstance(item, dict):
            continue
        jobs.append({
            "title": str(item.get("title") or "").strip(),
            "company": str(item.get("company_name") or "").strip(),
            "location": _clean_location(item.get("location")),
            "description": str(item.get("description") or ""),
            "url": str(item.get("url") or ""),
            "source": "Arbeitnow",
            "source_id": str(item.get("slug", "")),
            "job_type": "Remote" if item.get("remote") else "On-site",
            "salary": "",
        })
    return [job for job in jobs if job["title"] and job["company"] and job["url"]]


def discover_public_jobs(timeout=15):
    jobs = []
    errors = []
    for name, discover in (("Remotive", discover_remotive), ("Arbeitnow", discover_arbeitnow)):
        try:
            jobs.extend(discover(timeout=timeout))
        except requests.RequestException as exc:
            errors.append(f"{name}: {exc}")
        except (ValueError, TypeError) as exc:
            errors.append(f"{name}: invalid feed response ({exc})")
    return jobs, errors
