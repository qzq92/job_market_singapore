"""Job lifecycle management - expire stale postings and track status."""

from __future__ import annotations

from datetime import datetime, timezone

from job_agent.models.contracts import JobStatus, StoredJob
from job_agent.store.json_store import load_all_jobs, save_all_jobs


def expire_stale_jobs(max_age_days: int = 30) -> int:
    """Mark jobs older than max_age_days as expired. Returns count expired."""
    jobs = load_all_jobs()
    now = datetime.now(timezone.utc)
    expired_count = 0

    for job in jobs:
        if job.status in (JobStatus.EXPIRED, JobStatus.APPLIED, JobStatus.IN_PROGRESS):
            continue
        reference_date = job.posted_at or job.scraped_at or job.fetched_at
        if reference_date and (now - reference_date).days > max_age_days:
            job.status = JobStatus.EXPIRED
            expired_count += 1

    if expired_count > 0:
        save_all_jobs(jobs)
    return expired_count


def get_job_counts() -> dict[str, int]:
    """Return counts by status bucket."""
    jobs = load_all_jobs()
    counts: dict[str, int] = {status.value: 0 for status in JobStatus}
    counts["total"] = len(jobs)
    for job in jobs:
        counts[job.status.value] += 1
    return counts


def get_today_scraped_count() -> int:
    """Return count of jobs scraped today."""
    jobs = load_all_jobs()
    today = datetime.now(timezone.utc).date()
    return sum(
        1 for job in jobs
        if job.scraped_at and job.scraped_at.date() == today
    )


def filter_jobs(
    status: str | None = None,
    source: str | None = None,
    search_text: str | None = None,
    min_score: int | None = None,
    max_score: int | None = None,
    today_only: bool = False,
) -> list[StoredJob]:
    """Filter stored jobs by criteria."""
    jobs = load_all_jobs()
    results = []
    today = datetime.now(timezone.utc).date()

    for job in jobs:
        if status and job.status.value != status:
            continue
        if source and job.source_name != source:
            continue
        if search_text:
            blob = f"{job.title} {job.company} {job.description} {' '.join(job.tags)}".lower()
            if search_text.lower() not in blob:
                continue
        if min_score is not None and (job.ai_score is None or job.ai_score < min_score):
            continue
        if max_score is not None and (job.ai_score is None or job.ai_score > max_score):
            continue
        if today_only and (not job.scraped_at or job.scraped_at.date() != today):
            continue
        results.append(job)

    return results
